from fastapi import APIRouter, HTTPException

from app.db.session import GuestConn
from app.schemas.film import FilmDetailOut

router = APIRouter()


@router.get("/movies/{film_id}")
def get_movie(film_id: int, conn: GuestConn) -> FilmDetailOut:
    """Szczegóły filmu: opis, czas, wiek, gatunki, zwiastun i nadchodzące seanse."""
    film = conn.execute(
        "SELECT id AS film_id, title, description, duration_min, age_rating, trailer_url "
        "FROM v_films_public WHERE id = ?",
        (film_id,),
    ).fetchone()
    if film is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    genres = conn.execute(
        "SELECT g.name FROM film_genres fg JOIN genres g ON g.id = fg.genre_id "
        "WHERE fg.film_id = ? ORDER BY g.name",
        (film_id,),
    ).fetchall()
    # Widok v_upcoming_screenings zwraca tylko seanse, które jeszcze się nie zaczęły (BR1.1).
    screenings = conn.execute(
        "SELECT screening_id, room_id, room_name, start_time, base_price_grosze "
        "FROM v_upcoming_screenings WHERE film_id = ? ORDER BY start_time",
        (film_id,),
    ).fetchall()
    return FilmDetailOut(
        **dict(film),
        genres=[row["name"] for row in genres],
        screenings=[dict(row) for row in screenings],
    )
