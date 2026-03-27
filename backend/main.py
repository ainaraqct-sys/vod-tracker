import logging
import asyncio
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routes.movies import router as movies_router
from app.scheduler import start_scheduler
from app.database import SessionLocal
from app.service import full_scrape_and_save

logging.basicConfig(level=logging.INFO)

# Windows requiert ProactorEventLoop pour les sous-processus (Playwright)
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables
    Base.metadata.create_all(bind=engine)
    # Initial scrape on startup
    db = SessionLocal()
    try:
        await full_scrape_and_save(db)
    finally:
        db.close()
    # Start scheduler
    start_scheduler()
    yield

app = FastAPI(title="VOD Tracker API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(movies_router)

@app.get("/health")
def health():
    return {"status": "ok"}
