from fastapi import APIRouter, Depends, Response

from app.core.auth import require_admin
from app.schemas.film import FilmSaved

router = APIRouter(
    prefix="/admin/films", tags=["admin"], dependencies=[Depends(require_admin)]
)

@router.post("")
def create_film() -> FilmSaved:
    return FilmSaved(film_id=111)

@router.put("/{film_id}")
def update_film(film_id: int) -> FilmSaved:
    return FilmSaved(film_id=111)

@router.delete("/{film_id}")
def delete_film(film_id: int) -> Response:
    return Response()