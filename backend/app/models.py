from sqlalchemy import Column, Integer, String, Text, Date, DateTime, JSON, func
from app.database import Base

class Movie(Base):
    __tablename__ = "movies"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, index=True)
    original_title = Column(String(500))
    release_date = Column(Date, index=True)
    synopsis = Column(Text)
    poster_url = Column(String(1000))
    trailer_url = Column(String(1000))
    platforms = Column(JSON, default=list)   # ["Netflix", "Prime Video", ...]
    genres = Column(JSON, default=list)
    sources = Column(JSON, default=list)     # ["justwatch", "bluray", "releases"]
    tmdb_id = Column(Integer, unique=True, nullable=True)
    slug = Column(String(600), unique=True, index=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
