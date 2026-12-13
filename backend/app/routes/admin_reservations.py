import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.auth import require_admin
from app.core.errors import DomainError, classify_error
from app.core.ids import decode_reservation_code
from app.db.connection import write_tx
from app.db.session import AdminConn, ClockDep

router = APIRouter(
    prefix="/admin/reservations", tags=["admin"], dependencies=[Depends(require_admin)]
)


@router.delete("/{code}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_reservation(code: str, conn: AdminConn, clock: ClockDep) -> Response:
    """Anuluje rezerwację (admin)."""
    reservation_id = decode_reservation_code(code)
    if reservation_id is None:
        raise DomainError(404, "RESERVATION_NOT_FOUND")

    try:
        with write_tx(conn):
            updated = conn.execute(
                "UPDATE reservations SET status = 'cancelled', cancelled_at = ? WHERE id = ?",
                (int(clock()), reservation_id),
            )
            if updated.rowcount == 0:
                raise DomainError(404, "RESERVATION_NOT_FOUND")
    except sqlite3.IntegrityError as exc:
        status_code, code = classify_error(exc)
        raise HTTPException(status_code=status_code, detail=code) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
