"""
mailer.py — Send the daily leads Excel file via email (SMTP / Gmail).
"""

import smtplib
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import config


HTML_TEMPLATE = """\
<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ font-family: Arial, sans-serif; color: #1a1a2e; background: #f5f9ff; margin: 0; padding: 0; }}
    .container {{ max-width: 560px; margin: 30px auto; background: #fff;
                  border-radius: 8px; overflow: hidden;
                  box-shadow: 0 2px 12px rgba(0,0,0,0.10); }}
    .header {{ background: #1A237E; padding: 28px 32px; text-align: center; }}
    .header h1 {{ color: #fff; margin: 0; font-size: 22px; letter-spacing: 1px; }}
    .header p  {{ color: #90CAF9; margin: 6px 0 0; font-size: 13px; }}
    .body   {{ padding: 28px 32px; }}
    .stat-row {{ display: flex; justify-content: space-around; margin: 20px 0; }}
    .stat {{ text-align: center; }}
    .stat .num {{ font-size: 36px; font-weight: bold; color: #1565C0; }}
    .stat .lbl {{ font-size: 12px; color: #607D8B; margin-top: 4px; }}
    .divider {{ border: none; border-top: 1px solid #E3F2FD; margin: 20px 0; }}
    .niche-list {{ list-style: none; padding: 0; margin: 0; }}
    .niche-list li {{ padding: 8px 0; border-bottom: 1px solid #E3F2FD;
                      display: flex; justify-content: space-between; font-size: 14px; }}
    .niche-list li:last-child {{ border-bottom: none; }}
    .badge {{ background: #E3F2FD; color: #1565C0; border-radius: 12px;
              padding: 2px 10px; font-size: 12px; font-weight: bold; }}
    .footer {{ background: #1A237E; padding: 16px 32px; text-align: center;
               color: #90CAF9; font-size: 11px; }}
    .cta {{ display: inline-block; margin: 20px 0 8px;
            background: #1565C0; color: #fff; padding: 12px 28px;
            border-radius: 6px; text-decoration: none; font-size: 14px;
            font-weight: bold; letter-spacing: 0.5px; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>📦 Daily Marketplace Leads</h1>
      <p>{date}</p>
    </div>
    <div class="body">
      <p>Hi Flipper,</p>
      <p>Your daily lead sheet is ready. Here's today's summary:</p>
      <div class="stat-row">
        <div class="stat">
          <div class="num">{total}</div>
          <div class="lbl">Total Leads</div>
        </div>
        <div class="stat">
          <div class="num">{niches}</div>
          <div class="lbl">Niches</div>
        </div>
        <div class="stat">
          <div class="num">{fresh_pct}%</div>
          <div class="lbl">Posted &lt;24h</div>
        </div>
      </div>
      <hr class="divider">
      <strong style="font-size:13px; color:#607D8B;">BREAKDOWN BY NICHE</strong>
      <ul class="niche-list">
        {niche_rows}
      </ul>
      <hr class="divider">
      <p style="font-size:13px; color:#607D8B;">
        The Excel file is attached. Each niche has its own tab.<br>
        Listing URLs are clickable — click any row to open directly on Facebook.
      </p>
    </div>
    <div class="footer">
      Automated Lead Service · Unsubscribe · Powered by FBLeadBot
    </div>
  </div>
</body>
</html>
"""


def build_niche_rows(leads: list[dict]) -> str:
    niche_map: dict[str, int] = {}
    for lead in leads:
        n = lead.get("niche", "Other")
        niche_map[n] = niche_map.get(n, 0) + 1
    rows = ""
    for niche, count in sorted(niche_map.items()):
        rows += f'<li><span>{niche}</span><span class="badge">{count} leads</span></li>\n'
    return rows


def build_email(leads: list[dict], attachment_path: Path) -> MIMEMultipart:
    run_date = datetime.now().strftime("%B %d, %Y — %H:%M")

    # Stats
    total = len(leads)
    niches = len({l.get("niche") for l in leads})
    fresh = sum(
        1 for l in leads
        if l.get("posted_at") and
        (datetime.now() - datetime.strptime(l["posted_at"], "%Y-%m-%d %H:%M")).total_seconds() <= 86400
    )
    fresh_pct = round(fresh / total * 100) if total else 0

    html_body = HTML_TEMPLATE.format(
        date=run_date,
        total=total,
        niches=niches,
        fresh_pct=fresh_pct,
        niche_rows=build_niche_rows(leads),
    )

    msg = MIMEMultipart("mixed")
    msg["From"]    = config.SMTP_USER
    msg["Subject"] = config.EMAIL_SUBJECT.format(date=datetime.now().strftime("%Y-%m-%d"))

    # HTML body
    alt_part = MIMEMultipart("alternative")
    plain = MIMEText(
        f"Daily FB Marketplace Leads — {run_date}\n"
        f"Total: {total} leads across {niches} niches.\n"
        f"See the attached Excel file.",
        "plain"
    )
    html  = MIMEText(html_body, "html")
    alt_part.attach(plain)
    alt_part.attach(html)
    msg.attach(alt_part)

    # Excel attachment
    with open(attachment_path, "rb") as f:
        part = MIMEApplication(f.read(), Name=attachment_path.name)
        part["Content-Disposition"] = f'attachment; filename="{attachment_path.name}"'
        msg.attach(part)

    return msg


def send_email(leads: list[dict], attachment_path: Path):
    if not config.EMAIL_ENABLED:
        print("[EMAIL] Disabled in config. Skipping.")
        return
    if not leads:
        print("[EMAIL] No leads — skipping email.")
        return

    msg = build_email(leads, attachment_path)

    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            for recipient in config.EMAIL_RECIPIENTS:
                msg["To"] = recipient
                server.sendmail(config.SMTP_USER, recipient, msg.as_string())
                print(f"[EMAIL] ✅ Sent to {recipient}")
    except Exception as e:
        print(f"[EMAIL] ❌ Failed: {e}")
