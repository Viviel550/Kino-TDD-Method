from datetime import datetime

from pydantic import BaseModel, Field


class FilmScreeningOut(BaseModel):
    """Nadchodzący seans na stronie filmu (GET /films/{id}). którego używa FilmDetailOut"""

    screening_id: int
    room_id: int
    room_name: str
    start_time: datetime  # w bazie sekundy unix (UTC), w JSON ISO 8601, np. 2026-11-23T15:00:00Z
    base_price_grosze: int


class FilmDetailOut(BaseModel):
    """Szczegóły filmu wraz z nadchodzącymi seansami (GET /films/{id})."""

    film_id: int
    title: str
    description: str | None
    duration_min: int
    age_rating: int
    trailer_url: str | None
    genres: list[str]
    screenings: list[FilmScreeningOut]


class FilmSaved(BaseModel):
    """ID zapisanego filmu"""

    film_id: int


class FilmWrite(BaseModel):
    """Dane filmu przy dodawaniu i edycji (POST/PUT /admin/films)."""

    title: str
    description: str | None = None
    duration_min: int = Field(alias="durationMin")
    age_rating: int = Field(default=0, alias="ageRating")
    trailer_url: str | None = Field(default=None, alias="trailerUrl")
    genres: list[str] = Field(default_factory=list)  # nazwy gatunków
