from fastapi import APIRouter, Depends, Response

from app.core.auth import require_admin

router = APIRouter(
    prefix="/admin/reservations", tags=["admin"], dependencies=[Depends(require_admin)]
)


@router.delete("/{code}")
def cancel_reservation(code: str) -> Response:
    return Response()
