# FB Marketplace Lead Scraper

Automated daily scraper → formatted Excel → email delivery.

---

## File Structure

```
fb_marketplace_scraper/
├── config.py          ← ALL settings (credentials, keywords, email)
├── fb_scraper.py      ← Playwright scraper (login + search + description)
├── excel_export.py    ← Professional .xlsx formatter
├── mailer.py          ← HTML email + attachment delivery
├── main.py            ← Runner & daily scheduler
├── requirements.txt
└── output/            ← Excel files saved here (auto-created)
```

---

## Setup (5 minutes)

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Edit config.py
Open `config.py` and fill in:

```python
FB_EMAIL    = "your_facebook_email@gmail.com"
FB_PASSWORD = "your_facebook_password"
```

Set your watchlists (keyword, price range, location, niche, time window):
```python
WATCHLISTS = [
    {
        "niche":         "Electronics",
        "keywords":      ["iphone 13", "samsung s22", "macbook"],
        "min_price":     50,
        "max_price":     600,
        "max_hours_old": 24,
        "location":      "London",
        "radius_km":     40,
    },
    ...
]
```

Set email delivery:
```python
SMTP_USER        = "your_gmail@gmail.com"
SMTP_PASSWORD    = "xxxx xxxx xxxx xxxx"  # Gmail App Password
EMAIL_RECIPIENTS = ["flipper1@email.com", "flipper2@email.com"]
```

> **Gmail App Password**: Go to Google Account → Security → 2-Step Verification → App Passwords → Generate one for "Mail".

### 3. Run once (test)
```bash
python main.py
```

### 4. Run on a schedule (daily at 7:00 AM)
```bash
python main.py schedule
```
Change the time in config.py:
```python
SCHEDULE_TIME = "07:00"
```

### 5. Run in background (Linux/Mac server)
```bash
nohup python main.py schedule > scraper.log 2>&1 &
```

---

## Output — Excel File

Each daily run produces `output/fb_leads_YYYY-MM-DD.xlsx` with:

| Sheet | Contents |
|---|---|
| 📋 Summary | Lead count by niche, run date, totals |
| 📦 All Leads | Every lead with sortable/filterable table |
| 📱 Electronics | Filtered niche tab (one per niche) |
| 🛋️ Furniture | Filtered niche tab |
| 🚗 Cars | Filtered niche tab |

**Columns per lead:**
- Niche / Keyword
- Listing Title
- Price
- Condition (New / Used / Good / Fair)
- Location
- Posted At (parsed timestamp)
- Description (full listing text)
- Seller Name
- Listing URL (clickable hyperlink)
- Scraped At

---

## Account Safety Tips

Since this uses your FB account:

1. **Use HEADLESS = False** first run to visually confirm login works
2. **Don't run more than 3–4 watchlists per session** — keep it reasonable
3. **Keep REQUEST_DELAY = (2, 5)** — don't lower it
4. **Run once daily** — not every hour
5. **Have a backup FB account** ready in case of temporary restrictions

If FB shows a checkpoint/CAPTCHA → set `HEADLESS = False`, log in manually once, then the session cookie is saved and reused.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Login failed` | Set `HEADLESS = False`, check screenshot `login_error.png` |
| Session keeps expiring | Log in manually once with `HEADLESS = False` |
| No listings found | FB changed their HTML — check selectors in `fb_scraper.py` |
| Email not sending | Use Gmail App Password, not your account password |
| `playwright install` fails | Run `pip install playwright` first, then `playwright install chromium` |
