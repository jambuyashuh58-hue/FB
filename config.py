# ─────────────────────────────────────────────
#  FB MARKETPLACE SCRAPER — CONFIGURATION
# ─────────────────────────────────────────────

# ── Facebook Credentials ──────────────────────
FB_EMAIL    = "your_email@example.com"
FB_PASSWORD = "your_password"

# ── Search Watchlists ─────────────────────────
# Each watchlist = one search job. Add as many as you need.
WATCHLISTS = [
    {
        "niche":       "Electronics",
        "keywords":    ["iphone", "macbook", "playstation"],
        "min_price":   50,
        "max_price":   800,
        "max_hours_old": 24,          # only listings posted within this window
        "location":    "London",
        "radius_km":   40,
    },
    {
        "niche":       "Furniture",
        "keywords":    ["sofa", "dining table", "wardrobe"],
        "min_price":   20,
        "max_price":   500,
        "max_hours_old": 48,
        "location":    "Manchester",
        "radius_km":   30,
    },
    {
        "niche":       "Cars",
        "keywords":    ["ford focus", "honda civic", "toyota"],
        "min_price":   500,
        "max_price":   8000,
        "max_hours_old": 24,
        "location":    "Birmingham",
        "radius_km":   60,
    },
]

# ── Email Delivery ────────────────────────────
EMAIL_ENABLED   = True
SMTP_HOST       = "smtp.gmail.com"
SMTP_PORT       = 587
SMTP_USER       = "your_email@gmail.com"
SMTP_PASSWORD   = "your_app_password"          # Gmail App Password (not account password)
EMAIL_RECIPIENTS = [
    "flipper1@example.com",
    "flipper2@example.com",
]
EMAIL_SUBJECT   = "📦 Daily FB Marketplace Leads — {date}"

# ── Output ────────────────────────────────────
OUTPUT_DIR      = "output"                     # folder where .xlsx files are saved
HEADLESS        = True                         # False = show browser (useful for debugging)
SLOW_MO_MS      = 80                           # ms delay between Playwright actions
REQUEST_DELAY   = (2, 5)                       # random pause between requests (min, max seconds)

# ── Scheduler ─────────────────────────────────
SCHEDULE_TIME   = "07:00"                      # daily run time (24h format, local timezone)
