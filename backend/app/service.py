"""
Orchestration : scrape dvdsreleasedates, enrichit via TMDB, déduplique et persiste.
"""
import asyncio
import re
import logging
from sqlalchemy.orm import Session
from app.models import Movie
from app.scrapers.dvdsreleasedates import scrape_dvdsreleasedates
from app.scrapers.tmdb import enrich_from_tmdb
from app.scrapers.base import MovieData

logger = logging.getLogger(__name__)

def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[\s_-]+", "-", text)

def deduplicate(movies: list[MovieData]) -> list[MovieData]:
    seen: dict[str, MovieData] = {}
    for m in movies:
        key = slugify(m.title)
        if key not in seen:
            seen[key] = m
        else:
            existing = seen[key]
            if not existing.release_date and m.release_date:
                existing.release_date = m.release_date
            if not existing.poster_url and m.poster_url:
                existing.poster_url = m.poster_url
    return list(seen.values())

async def enrich_movies(movies: list[MovieData]) -> list[MovieData]:
    async def enrich_one(m: MovieData) -> MovieData:
        try:
            year = m.release_date.year if m.release_date else None
            data = await enrich_from_tmdb(m.title, year)
            if data:
                m.tmdb_id = data.get("tmdb_id")
                if not m.synopsis:
                    m.synopsis = data.get("synopsis")
                if not m.poster_url:
                    m.poster_url = data.get("poster_url")
                if not m.trailer_url:
                    m.trailer_url = data.get("trailer_url")
        except Exception as e:
            logger.warning(f"TMDB enrich failed for '{m.title}': {e}")
        return m

    # Enrichissement par batch de 10 pour ne pas surcharger l'API TMDB
    results = []
    for i in range(0, len(movies), 10):
        batch = movies[i:i+10]
        enriched = await asyncio.gather(*[enrich_one(m) for m in batch])
        results.extend(enriched)
        await asyncio.sleep(0.5)
    return results

def upsert_movies(db: Session, movies: list[MovieData]):
    for m in movies:
        slug = slugify(m.title)
        existing = db.query(Movie).filter(Movie.slug == slug).first()
        if existing:
            existing.release_date = m.release_date or existing.release_date
            existing.synopsis = m.synopsis or existing.synopsis
            existing.poster_url = m.poster_url or existing.poster_url
            existing.trailer_url = m.trailer_url or existing.trailer_url
            if m.tmdb_id:
                existing.tmdb_id = m.tmdb_id
        else:
            db.add(Movie(
                title=m.title,
                slug=slug,
                release_date=m.release_date,
                synopsis=m.synopsis,
                poster_url=m.poster_url,
                trailer_url=m.trailer_url,
                sources=["dvdsreleasedates"],
                tmdb_id=m.tmdb_id,
            ))
    db.commit()

async def full_scrape_and_save(db: Session):
    logger.info("Starting scrape...")
    movies = await scrape_dvdsreleasedates()
    logger.info(f"Scraped {len(movies)} raw entries")
    deduped = deduplicate(movies)
    logger.info(f"After dedup: {len(deduped)} movies")
    enriched = await enrich_movies(deduped)
    logger.info("TMDB enrichment done")
    upsert_movies(db, enriched)
    logger.info("Scrape complete and saved.")
