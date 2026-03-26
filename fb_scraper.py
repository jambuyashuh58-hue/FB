"""
fb_scraper.py — Facebook Marketplace scraper using Playwright.
Handles login, search, listing extraction, and description deep-crawl.
"""

import asyncio
import json
import random
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, Page, BrowserContext

import config

SESSION_FILE = Path("session.json")


# ─────────────────────────────────────────────
#  UTILITIES
# ─────────────────────────────────────────────

def random_delay(min_s: float = None, max_s: float = None):
    lo, hi = config.REQUEST_DELAY if min_s is None else (min_s, max_s)
    time.sleep(random.uniform(lo, hi))


def parse_posted_time(raw: str) -> Optional[datetime]:
    """
    Convert FB relative time strings into datetime objects.
    Examples: "Just now", "5 minutes ago", "2 hours ago",
              "Yesterday at 3:00 PM", "1 day ago", "Monday at 10:00 AM"
    Returns None if unparseable.
    """
    now = datetime.now()
    raw = raw.strip().lower()

    if "just now" in raw or "moments ago" in raw:
        return now

    # "X minutes ago"
    m = re.search(r"(\d+)\s*min", raw)
    if m:
        return now - timedelta(minutes=int(m.group(1)))

    # "X hours ago"
    m = re.search(r"(\d+)\s*hour", raw)
    if m:
        return now - timedelta(hours=int(m.group(1)))

    # "X days ago" / "1 day ago"
    m = re.search(r"(\d+)\s*day", raw)
    if m:
        return now - timedelta(days=int(m.group(1)))

    # "yesterday at HH:MM AM/PM"
    if "yesterday" in raw:
        m = re.search(r"(\d{1,2}):(\d{2})\s*(am|pm)", raw)
        if m:
            h, mi, period = int(m.group(1)), int(m.group(2)), m.group(3)
            if period == "pm" and h != 12:
                h += 12
            if period == "am" and h == 12:
                h = 0
            base = (now - timedelta(days=1)).replace(hour=h, minute=mi, second=0)
            return base
        return now - timedelta(days=1)

    # "Monday at 10:00 AM" — assume within last 7 days
    days_of_week = ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"]
    for i, day in enumerate(days_of_week):
        if day in raw:
            target_weekday = i
            days_ago = (now.weekday() - target_weekday) % 7
            if days_ago == 0:
                days_ago = 7
            m = re.search(r"(\d{1,2}):(\d{2})\s*(am|pm)", raw)
            if m:
                h, mi, period = int(m.group(1)), int(m.group(2)), m.group(3)
                if period == "pm" and h != 12:
                    h += 12
                if period == "am" and h == 12:
                    h = 0
                base = (now - timedelta(days=days_ago)).replace(hour=h, minute=mi, second=0)
                return base

    return None


def is_within_window(posted_at: Optional[datetime], max_hours: int) -> bool:
    if posted_at is None:
        return True  # include if we can't parse the time
    return (datetime.now() - posted_at).total_seconds() <= max_hours * 3600


# ─────────────────────────────────────────────
#  BROWSER SESSION MANAGEMENT
# ─────────────────────────────────────────────

async def save_session(context: BrowserContext):
    storage = await context.storage_state()
    SESSION_FILE.write_text(json.dumps(storage))
    print("[AUTH] Session saved.")


async def load_session(playwright) -> Optional[BrowserContext]:
    if not SESSION_FILE.exists():
        return None
    try:
        browser = await playwright.chromium.launch(
            headless=config.HEADLESS,
            slow_mo=config.SLOW_MO_MS,
            args=["--disable-blink-features=AutomationControlled"],
        )
        storage_state = json.loads(SESSION_FILE.read_text())
        context = await browser.new_context(
            storage_state=storage_state,
            viewport={"width": 1366, "height": 768},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        )
        print("[AUTH] Loaded existing session.")
        return context, browser
    except Exception as e:
        print(f"[AUTH] Session load failed: {e}. Will re-login.")
        return None


async def login(playwright) -> tuple:
    """Login to Facebook, return (context, browser)."""
    browser = await playwright.chromium.launch(
        headless=config.HEADLESS,
        slow_mo=config.SLOW_MO_MS,
        args=["--disable-blink-features=AutomationControlled"],
    )
    context = await browser.new_context(
        viewport={"width": 1366, "height": 768},
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        locale="en-US",
    )

    page = await context.new_page()
    await page.goto("https://www.facebook.com/", wait_until="networkidle")
    await asyncio.sleep(2)

    # Handle cookie consent banner (EU)
    try:
        await page.click('[data-testid="cookie-policy-manage-dialog-accept-button"]', timeout=4000)
    except Exception:
        pass

    # Fill login form
    await page.fill('#email', config.FB_EMAIL)
    await asyncio.sleep(random.uniform(0.5, 1.2))
    await page.fill('#pass', config.FB_PASSWORD)
    await asyncio.sleep(random.uniform(0.5, 1.0))
    await page.click('[data-testid="royal_login_button"]')
    await page.wait_for_load_state("networkidle")
    await asyncio.sleep(3)

    # Check if login succeeded
    if "checkpoint" in page.url or "login" in page.url:
        print("[AUTH] ⚠️  Login checkpoint or failed — check credentials or complete 2FA manually.")
        await page.screenshot(path="login_error.png")
        raise Exception("Login failed. Screenshot saved to login_error.png")

    print(f"[AUTH] ✅ Logged in as {config.FB_EMAIL}")
    await save_session(context)
    await page.close()
    return context, browser


async def get_context(playwright) -> tuple:
    """Return a valid (context, browser), reusing session if possible."""
    result = await load_session(playwright)
    if result:
        context, browser = result
        # Quick health check
        page = await context.new_page()
        await page.goto("https://www.facebook.com/marketplace/", wait_until="domcontentloaded")
        await asyncio.sleep(2)
        if "login" in page.url or "checkpoint" in page.url:
            print("[AUTH] Saved session expired. Re-logging in...")
            await page.close()
            await browser.close()
            SESSION_FILE.unlink(missing_ok=True)
            return await login(playwright)
        await page.close()
        return context, browser
    return await login(playwright)


# ─────────────────────────────────────────────
#  STAGE 1 — SEARCH GRID SCRAPER
# ─────────────────────────────────────────────

async def search_listings(page: Page, keyword: str, min_price: int, max_price: int, location: str) -> list[dict]:
    """
    Search FB Marketplace and return a list of basic listing dicts
    (id, title, price, location, posted_raw, url).
    """
    # Build search URL with filters
    encoded_kw = keyword.replace(" ", "%20")
    url = (
        f"https://www.facebook.com/marketplace/search?"
        f"query={encoded_kw}"
        f"&minPrice={min_price}"
        f"&maxPrice={max_price}"
        f"&sortBy=creation_time_descend"
    )

    print(f"  [SEARCH] Keyword='{keyword}' | £{min_price}–£{max_price} | {location}")
    await page.goto(url, wait_until="domcontentloaded")
    await asyncio.sleep(3)

    # Scroll to load more results (3 scrolls)
    for _ in range(3):
        await page.evaluate("window.scrollBy(0, 1200)")
        await asyncio.sleep(random.uniform(1.5, 2.5))

    # Extract listing cards
    listings = await page.evaluate("""
        () => {
            const results = [];
            // FB Marketplace listing cards match this pattern
            const cards = document.querySelectorAll('a[href*="/marketplace/item/"]');
            const seen = new Set();
            for (const card of cards) {
                const href = card.href || '';
                const idMatch = href.match(/marketplace\\/item\\/(\\d+)/);
                if (!idMatch) continue;
                const id = idMatch[1];
                if (seen.has(id)) continue;
                seen.add(id);

                // Title
                const titleEl = card.querySelector('span[dir="auto"]') ||
                                 card.querySelector('[class*="title"]');
                const title = titleEl ? titleEl.innerText.trim() : '';

                // Price — look for spans containing currency symbols
                let price = '';
                const spans = card.querySelectorAll('span');
                for (const s of spans) {
                    const t = s.innerText.trim();
                    if (/^[£$€₹¥]/.test(t) || /\\d.*\\d/.test(t)) {
                        price = t;
                        break;
                    }
                }

                // Location & time — second and third meaningful spans
                const allSpans = [...card.querySelectorAll('span[dir="auto"]')]
                    .map(s => s.innerText.trim())
                    .filter(t => t.length > 0);

                const location = allSpans[1] || '';
                const postedRaw = allSpans[2] || '';

                results.push({ id, title, price, location, posted_raw: postedRaw, url: href });
            }
            return results;
        }
    """)

    print(f"  [SEARCH] Found {len(listings)} cards")
    return listings


# ─────────────────────────────────────────────
#  STAGE 2 — DEEP CRAWL (Description Page)
# ─────────────────────────────────────────────

async def fetch_listing_detail(page: Page, listing: dict) -> dict:
    """Navigate to item page and extract full description + seller info."""
    url = f"https://www.facebook.com/marketplace/item/{listing['id']}/"
    try:
        await page.goto(url, wait_until="domcontentloaded")
        await asyncio.sleep(random.uniform(2, 3.5))

        detail = await page.evaluate("""
            () => {
                // Description — inside the listing detail block
                let description = '';
                const descSelectors = [
                    '[data-testid="marketplace-listing-description"]',
                    'div[class*="xz9dl7a"]',
                ];
                for (const sel of descSelectors) {
                    const el = document.querySelector(sel);
                    if (el) { description = el.innerText.trim(); break; }
                }
                // Fallback: find "Description" heading and grab next sibling text
                if (!description) {
                    const headings = [...document.querySelectorAll('span')];
                    for (let i = 0; i < headings.length; i++) {
                        if (headings[i].innerText.trim() === 'Description') {
                            description = headings[i + 1]?.innerText?.trim() || '';
                            break;
                        }
                    }
                }

                // Seller name — profile link text
                let seller = '';
                const sellerLink = document.querySelector('a[href*="/profile/"] span, a[href*="/groups/"] span');
                if (sellerLink) seller = sellerLink.innerText.trim();

                // Condition
                let condition = '';
                const spans = [...document.querySelectorAll('span')];
                for (const s of spans) {
                    if (/^(New|Used|Good|Fair|For parts)/i.test(s.innerText.trim())) {
                        condition = s.innerText.trim();
                        break;
                    }
                }

                return { description, seller, condition };
            }
        """)

        listing.update(detail)
    except Exception as e:
        print(f"  [DETAIL] Failed for {listing['id']}: {e}")
        listing.update({"description": "", "seller": "", "condition": ""})

    return listing


# ─────────────────────────────────────────────
#  MAIN SCRAPE RUNNER
# ─────────────────────────────────────────────

async def run_watchlist(context: BrowserContext, watchlist: dict) -> list[dict]:
    """Run all keywords for one watchlist config. Returns enriched leads."""
    all_leads = []
    seen_ids = set()

    page = await context.new_page()

    for keyword in watchlist["keywords"]:
        raw_listings = await search_listings(
            page,
            keyword=keyword,
            min_price=watchlist["min_price"],
            max_price=watchlist["max_price"],
            location=watchlist["location"],
        )

        for item in raw_listings:
            if item["id"] in seen_ids:
                continue
            seen_ids.add(item["id"])

            # Time filter
            posted_at = parse_posted_time(item.get("posted_raw", ""))
            if not is_within_window(posted_at, watchlist["max_hours_old"]):
                continue

            item["posted_at"] = posted_at.strftime("%Y-%m-%d %H:%M") if posted_at else ""
            item["niche"]     = watchlist["niche"]
            item["keyword"]   = keyword
            item["scraped_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")

            # Deep crawl for description
            await fetch_listing_detail(page, item)
            random_delay()
            all_leads.append(item)
            print(f"  [LEAD] {item['title'][:60]} | {item['price']} | {item['posted_raw']}")

    await page.close()
    print(f"[WATCHLIST] '{watchlist['niche']}' → {len(all_leads)} leads")
    return all_leads


async def scrape_all() -> list[dict]:
    """Entry point: run all watchlists and return combined leads."""
    all_leads = []

    async with async_playwright() as p:
        context, browser = await get_context(p)

        for watchlist in config.WATCHLISTS:
            print(f"\n[RUN] Watchlist: {watchlist['niche']} | {watchlist['location']}")
            leads = await run_watchlist(context, watchlist)
            all_leads.extend(leads)
            await asyncio.sleep(random.uniform(3, 6))  # pause between watchlists

        await browser.close()

    print(f"\n[DONE] Total leads collected: {len(all_leads)}")
    return all_leads
