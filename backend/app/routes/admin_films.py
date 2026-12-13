import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.auth import require_admin
from app.core.errors import classify_error
from app.db.connection import write_tx
from app.db.session import AdminConn, ClockDep
from app.schemas.film import FilmSaved, FilmWrite
from app.services.film_admin import ensure_film_active, set_genres

router = APIRouter(prefix="/admin/films", tags=["admin"], dependencies=[Depends(require_admin)])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_film(body: FilmWrite, conn: AdminConn) -> FilmSaved:
    try:
        with write_tx(conn):
            cur = conn.execute(
                "INSERT INTO films (title, description, duration_min, age_rating, trailer_url) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    body.title,
                    body.description,
                    body.duration_min,
                    body.age_rating,
                    body.trailer_url,
                ),
            )
            film_id = cur.lastrowid
            if film_id is None:  # po udanym insercie nie powinno mieć miejsca
                raise RuntimeError("INSERT nie zwrócił id filmu.")
            set_genres(conn, film_id, body.genres)
    except sqlite3.IntegrityError as exc:
        status_code, code = classify_error(exc)
        raise HTTPException(status_code=status_code, detail=code) from exc
    return FilmSaved(film_id=film_id)


@router.put("/{film_id}")
def update_film(film_id: int, body: FilmWrite, conn: AdminConn) -> FilmSaved:
    try:
        with write_tx(conn):
            ensure_film_active(conn, film_id)

            conn.execute(
                "UPDATE films SET title = ?, description = ?, duration_min = ?, "
                "age_rating = ?, trailer_url = ? WHERE id = ?",
                (
                    body.title,
                    body.description,
                    body.duration_min,
                    body.age_rating,
                    body.trailer_url,
                    film_id,
                ),
            )
            set_genres(conn, film_id, body.genres)
    except sqlite3.IntegrityError as exc:
        status_code, code = classify_error(exc)
        raise HTTPException(status_code=status_code, detail=code) from exc
    return FilmSaved(film_id=film_id)


@router.delete("/{film_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_film(film_id: int, conn: AdminConn, clock: ClockDep) -> Response:
    """Soft-delete filmu.
    Film z przyszłymi seansami, który ma aktywne rezerwacje jest blokowany przez trigger w bazie (BR8.2)
    """
    try:
        with write_tx(conn):
            ensure_film_active(conn, film_id)

            conn.execute("UPDATE films SET deleted_at = ? WHERE id = ?", (int(clock()), film_id))
    except sqlite3.IntegrityError as exc:
        status_code, code = classify_error(exc)
        raise HTTPException(status_code=status_code, detail=code) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
