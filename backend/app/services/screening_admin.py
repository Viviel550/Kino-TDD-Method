"""Zarządzanie seansami (UC9): reguły wyliczania końca seansu."""

from __future__ import annotations

import sqlite3


def screening_end_time(start_time: int, duration_min: int, cleaning_buffer_min: int) -> int:
    """Koniec seansu (Unix, UTC) = start filmu + czas filmu + przerwa techniczna sali."""
    return start_time + (duration_min + cleaning_buffer_min) * 60


def resolve_end_time(conn: sqlite3.Connection, film_id: int, room_id: int, start_time: int) -> int:
    """Wylicza koniec seansu (Unix, UTC) na podstawie czasu trwania filmu i przerwy technicznej sali."""
    row = conn.execute(
        "SELECT f.duration_min, r.cleaning_buffer_min "
        "FROM films f, rooms r WHERE f.id = ? AND r.id = ?",
        (film_id, room_id),
    ).fetchone()
    return screening_end_time(start_time, row["duration_min"], row["cleaning_buffer_min"])
