"""Zarządzanie seansami (UC9): reguły wyliczania końca seansu."""

from __future__ import annotations

import sqlite3

from app.core.errors import DomainError


def screening_end_time(start_time: int, duration_min: int, cleaning_buffer_min: int) -> int:
    """Koniec seansu (Unix, UTC) = start filmu + czas filmu + przerwa techniczna sali."""
    return start_time + (duration_min + cleaning_buffer_min) * 60


def resolve_end_time(conn: sqlite3.Connection, film_id: int, room_id: int, start_time: int) -> int:
    """Wylicza koniec seansu (Unix, UTC) na podstawie czasu trwania filmu i przerwy technicznej sali.
    Na początku sprawdza, czy film i sala istnieją.
    """
    film = conn.execute(
        "SELECT duration_min, deleted_at FROM films WHERE id = ?", (film_id,)
    ).fetchone()
    if film is None:
        raise DomainError(404, "FILM_NOT_FOUND")
    if film["deleted_at"] is not None:
        raise DomainError(404, "FILM_DELETED")

    room = conn.execute("SELECT cleaning_buffer_min FROM rooms WHERE id = ?", (room_id,)).fetchone()
    if room is None:
        raise DomainError(404, "ROOM_NOT_FOUND")

    return screening_end_time(start_time, film["duration_min"], room["cleaning_buffer_min"])
