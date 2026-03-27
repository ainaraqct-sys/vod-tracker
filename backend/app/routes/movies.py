from fastapi import APIRouter, Depends, Query, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional, List
from datetime import date
from pydantic import BaseModel
from app.database import get_db
from app.models import Movie
from app.service import full_scrape_and_save

router = APIRouter(prefix="/api/movies", tags=["movies"])

# --- Schemas ---
class MovieOut(BaseModel):
    id: int
    title: str
    original_title: Optional[str]
    release_date: Optional[date]
    synopsis: Optional[str]
    poster_url: Optional[str]
    trailer_url: Optional[str]
    platforms: Optional[list]
    genres: Optional[list]
    sources: Optional[list]

    class Config:
        from_attributes = True

class PaginatedMovies(BaseModel):
    total: int
    page: int
    per_page: int
    results: List[MovieOut]

# --- Endpoints ---
@router.get("", response_model=PaginatedMovies)
def list_movies(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    platform: Optional[str] = None,
    genre: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    sort: str = Query("release_date", enum=["release_date", "title"]),
):
    q = db.query(Movie)

    if search:
        q = q.filter(Movie.title.ilike(f"%{search}%"))
    if platform:
        q = q.filter(Movie.platforms.contains([platform]))
    if genre:
        q = q.filter(Movie.genres.contains([genre]))
    if from_date:
        q = q.filter(Movie.release_date >= from_date)
    if to_date:
        q = q.filter(Movie.release_date <= to_date)

    if sort == "title":
        q = q.order_by(Movie.title)
    else:
        q = q.order_by(Movie.release_date.desc().nullslast())

    total = q.count()
    movies = q.offset((page - 1) * per_page).limit(per_page).all()

    return {"total": total, "page": page, "per_page": per_page, "results": movies}

@router.get("/{movie_id}", response_model=MovieOut)
def get_movie(movie_id: int, db: Session = Depends(get_db)):
    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie

@router.post("/scrape")
async def trigger_scrape(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Manually trigger a scrape."""
    async def run():
        await full_scrape_and_save(db)
    background_tasks.add_task(run)
    return {"message": "Scrape started in background"}

@router.get("/meta/platforms")
def list_platforms(db: Session = Depends(get_db)):
    movies = db.query(Movie.platforms).all()
    platforms = set()
    for (p,) in movies:
        if p:
            platforms.update(p)
    return sorted(platforms)

@router.get("/meta/genres")
def list_genres(db: Session = Depends(get_db)):
    movies = db.query(Movie.genres).all()
    genres = set()
    for (g,) in movies:
        if g:
            genres.update(g)
    return sorted(genres)
