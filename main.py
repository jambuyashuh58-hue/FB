"""
main.py — Entry point.
  python main.py          → run once immediately
  python main.py schedule → run daily at SCHEDULE_TIME in config.py
"""

import asyncio
import sys
import time
from datetime import datetime

import schedule

import config
from fb_scraper import scrape_all
from excel_export import export_to_excel
from mailer import send_email


def run_job():
    print("\n" + "═" * 60)
    print(f"  FB MARKETPLACE SCRAPER  |  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("═" * 60)

    # 1. Scrape
    leads = asyncio.run(scrape_all())

    if not leads:
        print("[MAIN] No leads collected. Exiting.")
        return

    # 2. Export to Excel
    xlsx_path = export_to_excel(leads)

    # 3. Email
    send_email(leads, xlsx_path)

    print("\n" + "═" * 60)
    print(f"  ✅ DONE  |  {len(leads)} leads  |  Saved: {xlsx_path}")
    print("═" * 60 + "\n")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "once"

    if mode == "schedule":
        print(f"[SCHEDULER] Running daily at {config.SCHEDULE_TIME}. Press Ctrl+C to stop.")
        schedule.every().day.at(config.SCHEDULE_TIME).do(run_job)
        # Also run immediately on start
        run_job()
        while True:
            schedule.run_pending()
            time.sleep(30)
    else:
        run_job()
