from typing import Literal

from pydantic import BaseModel


class SeatOut(BaseModel):
    """Miejsce na mapie sali wraz ze statusem na danym seansie."""

    seat_id: int
    row_no: int
    seat_no: int
    status: Literal["free", "taken"]


class SeatMapOut(BaseModel):
    """Mapa sali dla seansu (GET /screenings/{id}/seats)."""

    screening_id: int
    bookable: bool  # false, gdy seans już się zaczął (rezerwacja wyłączona)
    seats: list[SeatOut]
