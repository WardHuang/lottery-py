from __future__ import annotations

import asyncio
from apscheduler.schedulers.background import BackgroundScheduler
from app.settings import settings
from infra.db import SessionLocal
from app.services import crawl_draws, crawl_authors_17500_dlt

def start_scheduler():
    sched = BackgroundScheduler(timezone=settings.timezone)
    if settings.enable_scheduler:
        sched.add_job(_job_crawl, "interval", minutes=settings.sched_crawl_minutes, id="crawl_job", replace_existing=True)
        sched.start()
    return sched

def _job_crawl():
    db = SessionLocal()
    try:
        asyncio.run(crawl_draws(db, settings.default_game_code))
        # only dlt authors for now
        asyncio.run(crawl_authors_17500_dlt(db))
    finally:
        db.close()
