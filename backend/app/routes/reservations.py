import sqlite3
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

from app.core.errors import classify_error
from app.core.ids import encode_reservation_code, uuid7
from app.db.connection import write_tx
from app.db.session import ClockDep, GuestConn
from app.schemas.reservation import ReservationCreate, ReservationCreated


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
