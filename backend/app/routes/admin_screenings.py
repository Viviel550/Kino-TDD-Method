import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.auth import require_admin
from app.core.errors import DomainError, classify_error
from app.core.ids import encode_reservation_code
from app.db.connection import write_tx
from app.db.session import AdminConn
from app.schemas.reservation import AdminReservationOut, ReservedSeat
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


@router.delete("/{screening_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_screening(screening_id: int, conn: AdminConn) -> Response:
    """Usuwa seans. Seans z rezerwacjami blokuje klucz obcy RESTRICT (historia jest trwała)."""
    try:
        with write_tx(conn):
            deleted = conn.execute("DELETE FROM screenings WHERE id = ?", (screening_id,)).rowcount
    except sqlite3.IntegrityError as exc:
        status_code, code = classify_error(exc)
        raise HTTPException(status_code=status_code, detail=code) from exc
    if deleted == 0:
        raise HTTPException(status_code=404, detail="SCREENING_NOT_FOUND")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{screening_id}")
def update_screening(screening_id: int, body: ScreeningWrite, conn: AdminConn) -> ScreeningSaved:
    """Zastępuje dane seansu; reguły pilnują triggery (kolizje, przeszłość, rezerwacje)."""
    start = int(body.start_time.timestamp())
    try:
        with write_tx(conn):
            exists = conn.execute(
                "SELECT 1 FROM screenings WHERE id = ?", (screening_id,)
            ).fetchone()
            if exists is None:
                raise DomainError(404, "SCREENING_NOT_FOUND")
            end = resolve_end_time(conn, body.film_id, body.room_id, start)
            conn.execute(
                "UPDATE screenings SET film_id = ?, room_id = ?, start_time = ?, end_time = ?, "
                "base_price_grosze = ? WHERE id = ?",
                (body.film_id, body.room_id, start, end, body.price_grosze, screening_id),
            )
    except sqlite3.IntegrityError as exc:
        status_code, code = classify_error(exc)
        raise HTTPException(status_code=status_code, detail=code) from exc
    return ScreeningSaved(screening_id=screening_id)


@router.get("/{screening_id}/reservations")
def list_screening_reservations(screening_id: int, conn: AdminConn) -> list[AdminReservationOut]:
    """Rezerwacje seansu (także anulowane) wraz z miejscami"""
    exists = conn.execute("SELECT 1 FROM screenings WHERE id = ?", (screening_id,)).fetchone()
    if exists is None:
        raise DomainError(404, "SCREENING_NOT_FOUND")

    reservations = conn.execute(
        "SELECT code, customer_name, email, status FROM v_reservation_details "
        "WHERE screening_id = ? ORDER BY created_at, code",
        (screening_id,),
    ).fetchall()
    seats_by_code: dict[str, list[ReservedSeat]] = {}
    seats = conn.execute(
        "SELECT s.code, s.seat_id, s.row_no, s.seat_no FROM v_reservation_seats s "
        "JOIN v_reservation_details d ON d.code = s.code "
        "WHERE d.screening_id = ? ORDER BY s.row_no, s.seat_no",
        (screening_id,),
    )
    for seat in seats:
        seats_by_code.setdefault(seat["code"], []).append(
            ReservedSeat(seat_id=seat["seat_id"], row_no=seat["row_no"], seat_no=seat["seat_no"])
        )

    return [
        AdminReservationOut(
            code=encode_reservation_code(row["code"]),
            customer_name=row["customer_name"],
            email=row["email"],
            status=row["status"],
            seats=seats_by_code.get(row["code"], []),
        )
        for row in reservations
    ]
