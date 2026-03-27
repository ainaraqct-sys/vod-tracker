"""
Scraper pour dvdsreleasedates.com - sorties digitales HD.
Utilise Playwright car la page est rendue en JS + popup RGPD.
Scrape les mois de 2026 dynamiquement.
"""
import asyncio
import re
from datetime import datetime, date
from typing import List
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
from app.scrapers.base import MovieData
import logging

logger = logging.getLogger(__name__)

BASE_URL = "https://www.dvdsreleasedates.com/digital-releases/{year}/{month}/digital-hd-releases-{month_name}-{year}"

MONTHS = {
    1: "january", 2: "february", 3: "march", 4: "april",
    5: "may", 6: "june", 7: "july", 8: "august",
    9: "september", 10: "october", 11: "november", 12: "december",
}

def months_to_scrape() -> list[tuple[int, int]]:
    """Retourne les mois de 2026 à scraper : mois courant jusqu'à +6 mois."""
    today = date.today()
    result = []
    for month in range(1, 13):
        result.append((2026, month))
    return result

async def scrape_month(page, year: int, month: int) -> List[MovieData]:
    movies = []
    url = BASE_URL.format(year=year, month=month, month_name=MONTHS[month])

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2)
        content = await page.content()
    except Exception as e:
        logger.warning(f"dvdsreleasedates: failed to load {url}: {e}")
        return []

    soup = BeautifulSoup(content, "lxml")

    # La page a un seul tbody avec des tr alternant dates et films.
    # On parcourt les tr en gardant la dernière date vue.
    current_date = None
    for tr in soup.select("tr"):
        date_td = tr.select_one("td.reldate")
        if date_td:
            date_text = re.sub(r"\(.*?\)", "", date_td.get_text(separator=" ", strip=True)).strip()
            for fmt in ("%A %B %d, %Y", "%B %d, %Y"):
                try:
                    current_date = datetime.strptime(date_text, fmt).date()
                    break
                except Exception:
                    pass

        for title_td in tr.select("td.dvdcell"):
            if not current_date or current_date.year < 2026:
                continue

            title = title_td.get_text(separator="\n", strip=True).split("\n")[0].strip()
            if not title:
                continue

            poster_tag = title_td.select_one("img")
            poster_url = None
            if poster_tag:
                src = poster_tag.get("src", "")
                if src.startswith("http"):
                    poster_url = src
                elif src:
                    poster_url = "https://www.dvdsreleasedates.com" + src

            movies.append(MovieData(
                title=title,
                release_date=current_date,
                poster_url=poster_url,
                source="dvdsreleasedates",
            ))

    logger.info(f"dvdsreleasedates {MONTHS[month]} {year}: {len(movies)} films")

    # Déduplique par titre (la page contient parfois 2 tableaux identiques)
    seen = set()
    unique = []
    for m in movies:
        if m.title not in seen:
            seen.add(m.title)
            unique.append(m)
    return unique

async def scrape_dvdsreleasedates() -> List[MovieData]:
    """Lance Playwright dans un thread séparé pour éviter le conflit asyncio/Windows."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _scrape_sync)

def _scrape_sync() -> List[MovieData]:
    """Version synchrone qui tourne dans son propre thread avec sa propre boucle."""
    import asyncio as _asyncio
    new_loop = _asyncio.new_event_loop()
    try:
        return new_loop.run_until_complete(_scrape_async())
    finally:
        new_loop.close()

async def _scrape_async() -> List[MovieData]:
    all_movies = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122 Safari/537.36"
        )
        page = await context.new_page()

        # Première page : accepter le popup RGPD une seule fois
        first_url = BASE_URL.format(year=2026, month=3, month_name="march")
        try:
            await page.goto(first_url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(3)
            btn = page.locator("button.unic-agree-all-button")
            await btn.click(timeout=5000)
            await asyncio.sleep(2)
            logger.info("dvdsreleasedates: RGPD popup accepted")
        except Exception:
            pass  # Pas de popup ou déjà accepté

        for year, month in months_to_scrape():
            movies = await scrape_month(page, year, month)
            all_movies.extend(movies)
            await asyncio.sleep(1)  # Poli avec le serveur

        await browser.close()

    logger.info(f"dvdsreleasedates total: {len(all_movies)} films")
    return all_movies
