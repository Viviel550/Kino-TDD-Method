from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, StringConstraints


class ReservationCreate(BaseModel):
    screening_id: int = Field(alias="screeningId")
    seat_ids: list[int] = Field(alias="seatIds", min_length=1, max_length=6)
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    email: EmailStr


class ReservationCreated(BaseModel):
    code: str
