from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, StringConstraints


class ReservationCreate(BaseModel):
    screening_id: int = Field(alias="screeningId")
    seat_ids: list[int] = Field(alias="seatIds", min_length=1, max_length=6)
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    email: EmailStr


class ReservationCreated(BaseModel):
    code: str


class ReservedSeat(BaseModel):
    seat_id: int
    row_no: int
    seat_no: int


class ReservationDetail(BaseModel):
    code: str
    film_title: str
    screening_id: int
    start_time: int
    room_name: str
    status: str
    seats: list[ReservedSeat]


class AdminReservationOut(BaseModel):
    code: str
    customer_name: str
    email: EmailStr
    status: str
    seats: list[ReservedSeat]
