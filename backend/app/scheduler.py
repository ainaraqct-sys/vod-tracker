from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.config import settings
from app.database import SessionLocal
from app.service import full_scrape_and_save
import logging

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()

async def scheduled_scrape():
    db = SessionLocal()
    try:
        await full_scrape_and_save(db)
    except Exception as e:
        logger.error(f"Scheduled scrape failed: {e}")
    finally:
        db.close()

def start_scheduler():
    scheduler.add_job(
        scheduled_scrape,
        "interval",
        hours=settings.SCRAPE_INTERVAL_HOURS,
        id="scrape_job",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(f"Scheduler started — scraping every {settings.SCRAPE_INTERVAL_HOURS}h")
