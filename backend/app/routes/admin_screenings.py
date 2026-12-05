import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import require_admin
from app.core.errors import classify_error
from app.db.connection import write_tx
from app.db.session import AdminConn
from app.schemas.screening import ScreeningSaved, ScreeningWrite
from app.services.screening_admin import resolve_end_time

router = APIRouter(
    prefix="/admin/screenings", tags=["admin"], dependencies=[Depends(require_admin)]
)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_screening(body: ScreeningWrite, conn: AdminConn) -> ScreeningSaved:
    """Dodaje seans; kolizje, rozpoczęcie w przeszłości i cenę pilnuje baza (BR9.1-BR9.3)."""
    start = int(body.start_time.timestamp())
    try:
        with write_tx(conn):
            end = resolve_end_time(conn, body.film_id, body.room_id, start)
            cur = conn.execute(
                "INSERT INTO screenings (film_id, room_id, start_time, end_time, "
                "base_price_grosze) VALUES (?, ?, ?, ?, ?)",
                (body.film_id, body.room_id, start, end, body.price_grosze),
            )
            screening_id = cur.lastrowid
    except sqlite3.IntegrityError as exc:
        status_code, code = classify_error(exc)
        raise HTTPException(status_code=status_code, detail=code) from exc
    if screening_id is None:  # po udanym INSERT nie powinno się zdarzyć
        raise RuntimeError("INSERT nie zwrócił id seansu.")
    return ScreeningSaved(screening_id=screening_id)
