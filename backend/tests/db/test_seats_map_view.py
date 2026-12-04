from app.db.connection import connect


def seat_statuses(db_path, clock, screening_id):
    conn = connect(db_path, "guest", clock)
    try:
        rows = conn.execute(
            "SELECT row_no, seat_no, status FROM v_seat_map WHERE screening_id = ?",
            (screening_id,),
        )
        return {(row["row_no"], row["seat_no"]): row["status"] for row in rows}
    finally:
        conn.close()


def test_seats_of_cancelled_reservation_are_free_again(
    db_path, clock, add_film, add_screening, add_reservation, at
):  # UC3-BR3.2
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)
    add_reservation(screening_id, seats=[(1, 1), (1, 2)])
    add_reservation(screening_id, seats=[(3, 3)], status="cancelled")

    statuses = seat_statuses(db_path, clock, screening_id)

    assert statuses[(1, 1)] == "taken"
    assert statuses[(1, 2)] == "taken"
    assert statuses[(3, 3)] == "free"  # rezerwacja anulowana zwalnia miejsce


def test_reservation_for_another_screening_does_not_take_seats(
    db_path, clock, add_film, add_screening, add_reservation, at
):  # UC3-BR3.2
    film_id = add_film("Nocny Pociąg")
    reserved = add_screening(film_id, start_time=at("2026-11-23", 14), room_id=1)
    other = add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)  # ta sama sala
    add_reservation(reserved, seats=[(1, 1)])

    statuses = seat_statuses(db_path, clock, other)

    assert set(statuses.values()) == {"free"}


def bookable_flags(db_path, clock, screening_id):
    conn = connect(db_path, "guest", clock)
    try:
        rows = conn.execute(
            "SELECT bookable FROM v_seat_map WHERE screening_id = ?", (screening_id,)
        ).fetchall()
        return [bool(row["bookable"]) for row in rows]
    finally:
        conn.close()


def test_seat_map_of_past_screening_is_read_only(
    db_path, clock, add_film, add_screening, at
):  # UC3-A2
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-22", 18), room_id=1)
    assert set(bookable_flags(db_path, clock, screening_id)) == {
        True
    }  # teraz 12:00, seans przed nami

    clock.advance(7 * 3600)  # jest 19:00 UTC: seans już się rozpoczął

    flags = bookable_flags(db_path, clock, screening_id)
    assert len(flags) == 120  # mapa nadal zawiera wszystkie miejsca (tylko do odczytu)
    assert set(flags) == {False}  # ale rezerwacja jest wyłączona


def test_seat_map_of_screening_starting_exactly_now_is_not_bookable(
    db_path, clock, add_film, add_screening, at
):  # UC3-A2
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-22", 18), room_id=1)
    clock.advance(6 * 3600)  # dokładnie 18:00

    assert set(bookable_flags(db_path, clock, screening_id)) == {False}  # start_time > teraz
