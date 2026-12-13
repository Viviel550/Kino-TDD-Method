import sqlite3

import pytest

from app.db.connection import connect


def cancel_one_minute_before_start(
    role, db_path, clock, add_film, add_screening, add_reservation, at
):
    film_id = add_film("Nocny Pociąg")
    start_time = at("2026-11-23", 18)
    screening_id = add_screening(film_id, start_time=start_time)
    reservation_id = add_reservation(screening_id, seats=[(1, 1)])
    clock.advance(start_time - 60 - clock())
    conn = connect(db_path, role, clock)

    try:
        conn.execute(
            "UPDATE reservations SET status = 'cancelled', cancelled_at = ? WHERE id = ?",
            (int(clock()), reservation_id),
        )
        return conn.execute(
            "SELECT status FROM reservations WHERE id = ?", (reservation_id,)
        ).fetchone()[0]
    finally:
        conn.close()


def test_admin_is_exempt_from_cancellation_cutoff(
    db_path, clock, add_film, add_screening, add_reservation, at
):  # UC10-A2
    status = cancel_one_minute_before_start(
        "admin", db_path, clock, add_film, add_screening, add_reservation, at
    )

    assert status == "cancelled"


def test_guest_is_still_bound_by_cancellation_cutoff(
    db_path, clock, add_film, add_screening, add_reservation, at
):  # UC6-A3
    with pytest.raises(sqlite3.IntegrityError, match="CANT_CANCEL_LESS_THAN_30_MIN_BEFORE"):
        cancel_one_minute_before_start(
            "guest", db_path, clock, add_film, add_screening, add_reservation, at
        )
