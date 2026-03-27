"""
Enrichissement TMDB : synopsis + trailer YouTube pour un film donné.
"""
import httpx
from typing import Optional
from app.config import settings
import logging

logger = logging.getLogger(__name__)

TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"

async def enrich_from_tmdb(title: str, year: Optional[int] = None) -> dict:
    if not settings.TMDB_API_KEY:
        return {}

    async with httpx.AsyncClient(timeout=20) as client:
        # Recherche du film
        params = {"api_key": settings.TMDB_API_KEY, "query": title, "language": "fr-FR"}
        if year:
            params["year"] = year

        resp = await client.get(f"{TMDB_BASE}/search/movie", params=params)
        resp.raise_for_status()
        results = resp.json().get("results", [])

        if not results:
            return {}

        movie = results[0]
        tmdb_id = movie["id"]
        enriched = {
            "tmdb_id": tmdb_id,
            "synopsis": movie.get("overview") or None,
            "poster_url": f"{TMDB_IMAGE_BASE}{movie['poster_path']}" if movie.get("poster_path") else None,
        }

        # Trailer YouTube — d'abord en français, sinon en anglais
        for lang in ["fr-FR", "en-US"]:
            vresp = await client.get(
                f"{TMDB_BASE}/movie/{tmdb_id}/videos",
                params={"api_key": settings.TMDB_API_KEY, "language": lang}
            )
            videos = vresp.json().get("results", [])
            trailer = next(
                (v for v in videos if v.get("type") == "Trailer" and v.get("site") == "YouTube"),
                None
            )
            if trailer:
                enriched["trailer_url"] = f"https://www.youtube.com/watch?v={trailer['key']}"
                break

    return enriched
