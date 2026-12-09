import sqlite3
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

from app.core.errors import classify_error
from app.core.ids import decode_reservation_code, encode_reservation_code, uuid7
from app.db.connection import write_tx
from app.db.session import ClockDep, GuestConn
from app.schemas.reservation import ReservationCreate, ReservationCreated, ReservationDetail


class ReservationRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handler = super().get_route_handler()

        async def handle_request(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError as exc:
                errors = exc.errors()
                customer_fields = {("body", "name"), ("body", "email")}
                if any(tuple(error["loc"]) in customer_fields for error in errors):
                    raise HTTPException(
                        status_code=400, detail="Invalid customer name or email"
                    ) from exc
                if any(
                    tuple(error["loc"]) == ("body", "seatIds")
                    and error["type"] in {"too_short", "too_long"}
                    for error in errors
                ):
                    raise HTTPException(
                        status_code=400, detail="Select between 1 and 6 seats"
                    ) from exc
                raise

        return handle_request


router = APIRouter(route_class=ReservationRoute)


@router.post(
    "/reservations",
    status_code=status.HTTP_201_CREATED,
    responses={400: {"description": "Invalid customer name, email or seat count"}},
)
def create_reservation(
    reservation: ReservationCreate, conn: GuestConn, clock: ClockDep
) -> ReservationCreated:
    """Zapisuje rezerwację wraz z miejscami i zwraca jej kod."""
    now = clock()
    reservation_id = uuid7(now)
    try:
        with write_tx(conn):
            conn.execute(
                "INSERT INTO reservations (id, screening_id, customer_name, email, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    reservation_id,
                    reservation.screening_id,
                    reservation.name,
                    reservation.email,
                    int(now),
                ),
            )
            conn.executemany(
                "INSERT INTO reservation_seats (reservation_id, screening_id, seat_id) "
                "VALUES (?, ?, ?)",
                [
                    (reservation_id, reservation.screening_id, seat_id)
                    for seat_id in reservation.seat_ids
                ],
            )
    except sqlite3.IntegrityError as exc:
        status_code, error_code = classify_error(exc)
        raise HTTPException(status_code=status_code, detail=error_code) from exc

    return ReservationCreated(code=encode_reservation_code(reservation_id))


@router.get("/reservations/{code}", responses={404: {"description": "Reservation not found"}})
def get_reservation(code: str, conn: GuestConn) -> ReservationDetail:
    """Zwraca film, seans, miejsca i status rezerwacji o podanym kodzie."""
    reservation_id = decode_reservation_code(code)
    if reservation_id is None:
        raise HTTPException(status_code=404, detail="Reservation not found")

    reservation = conn.execute(
        "SELECT film_title, screening_id, start_time, room_name, status "
        "FROM v_reservation_details WHERE code = ?",
        (reservation_id,),
    ).fetchone()
    if reservation is None:
        raise HTTPException(status_code=404, detail="Reservation not found")

    seats = conn.execute(
        "SELECT seat_id, row_no, seat_no FROM v_reservation_seats "
        "WHERE code = ? ORDER BY row_no, seat_no",
        (reservation_id,),
    ).fetchall()
    return ReservationDetail(
        code=encode_reservation_code(reservation_id) if len(code) == 26 else reservation_id,
        **dict(reservation),
        seats=[dict(seat) for seat in seats],
    )


@router.delete(
    "/reservations/{code}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        404: {"description": "Reservation not found"},
        409: {"description": "Reservation is not active"},
        422: {"description": "Less than 30 minutes until the screening"},
    },
)
def cancel_reservation(code: str, conn: GuestConn, clock: ClockDep) -> Response:
    """Anuluje rezerwację o podanym kodzie i zwalnia jej miejsca."""
    reservation_id = decode_reservation_code(code)
    if reservation_id is None:
        raise HTTPException(status_code=404, detail="Reservation not found")

    try:
        with write_tx(conn):
            updated = conn.execute(
                "UPDATE reservations SET status = 'cancelled', cancelled_at = ? WHERE id = ?",
                (int(clock()), reservation_id),
            )
            if updated.rowcount == 0:
                raise HTTPException(status_code=404, detail="Reservation not found")
    except sqlite3.IntegrityError as exc:
        status_code, error_code = classify_error(exc)
        raise HTTPException(status_code=status_code, detail=error_code) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)
