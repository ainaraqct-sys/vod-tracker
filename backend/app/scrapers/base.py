from dataclasses import dataclass, field
from datetime import date
from typing import Optional

@dataclass
class MovieData:
    title: str
    release_date: Optional[date] = None
    synopsis: Optional[str] = None
    poster_url: Optional[str] = None
    trailer_url: Optional[str] = None
    platforms: list = field(default_factory=list)
    genres: list = field(default_factory=list)
    source: str = ""
    tmdb_id: Optional[int] = None
    original_title: Optional[str] = None
