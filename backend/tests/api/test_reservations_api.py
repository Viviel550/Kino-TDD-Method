from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import pytest

from app.core.ids import encode_reservation_code
from app.db.connection import connect


def test_reserves_one_free_seat(client, add_film, add_screening, at):  # UC4-M
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)
    seats_url = f"/screenings/{screening_id}/seats"
    seat = client.get(seats_url).json()["seats"][0]
    assert seat["status"] == "free"

    response = client.post(
        "/reservations",
        json={
            "screeningId": screening_id,
            "seatIds": [seat["seat_id"]],
            "name": "Jan Kowalski",
            "email": "jan@example.com",
        },
    )

    assert response.status_code == 201
    code = response.json()["code"]
    assert len(code) == 26
    assert set(code) <= set("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567")

    seats = client.get(seats_url).json()["seats"]
    assert {item["seat_id"] for item in seats if item["status"] == "taken"} == {seat["seat_id"]}


def test_taken_seat_returns_409(client, add_film, add_screening, add_reservation, at):  # UC4-A1
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    add_reservation(screening_id, seats=[(1, 1)])
    seats = client.get(f"/screenings/{screening_id}/seats").json()["seats"]
    seat = next(seat for seat in seats if (seat["row_no"], seat["seat_no"]) == (1, 1))
    assert seat["status"] == "taken"

    response = client.post(
        "/reservations",
        json={
            "screeningId": screening_id,
            "seatIds": [seat["seat_id"]],
            "name": "Anna Nowak",
            "email": "anna@example.com",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "SEAT_TAKEN"


@pytest.mark.parametrize(
    ("name", "email"),
    [
        ("Jan Kowalski", "invalid-email"),
        ("", "jan@example.com"),
        ("   ", "jan@example.com"),
    ],
)
def test_invalid_customer_data_returns_400(
    client, add_film, add_screening, at, name, email
):  # UC4-A2
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    seats_url = f"/screenings/{screening_id}/seats"
    seat = client.get(seats_url).json()["seats"][0]

    response = client.post(
        "/reservations",
        json={
            "screeningId": screening_id,
            "seatIds": [seat["seat_id"]],
            "name": name,
            "email": email,
        },
    )

    assert response.status_code == 400
    assert client.get(seats_url).json()["seats"][0]["status"] == "free"


@pytest.mark.parametrize(("seat_count", "expected_status"), [(0, 400), (6, 201), (7, 400)])
def test_reservation_seat_count_limit(
    client, add_film, add_screening, at, seat_count, expected_status
):  # UC4-A3, BR4.1
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    seats_url = f"/screenings/{screening_id}/seats"
    seats = client.get(seats_url).json()["seats"]
    seat_ids = [seat["seat_id"] for seat in seats[:seat_count]]

    response = client.post(
        "/reservations",
        json={
            "screeningId": screening_id,
            "seatIds": seat_ids,
            "name": "Jan Kowalski",
            "email": "jan@example.com",
        },
    )

    assert response.status_code == expected_status
    taken = {
        seat["seat_id"]
        for seat in client.get(seats_url).json()["seats"]
        if seat["status"] == "taken"
    }
    assert taken == (set(seat_ids) if expected_status == 201 else set())


@pytest.mark.parametrize("seconds_after_start", [0, 1])
def test_started_screening_cannot_be_reserved(
    client, add_film, add_screening, at, clock, seconds_after_start
):  # UC4-A4
    film_id = add_film("Nocny Pociąg")
    start_time = at("2026-11-23", 18)
    screening_id = add_screening(film_id, start_time=start_time)
    seats_url = f"/screenings/{screening_id}/seats"
    seat = client.get(seats_url).json()["seats"][0]
    clock.advance(start_time - clock() + seconds_after_start)

    response = client.post(
        "/reservations",
        json={
            "screeningId": screening_id,
            "seatIds": [seat["seat_id"]],
            "name": "Jan Kowalski",
            "email": "jan@example.com",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "SCREENING_NOT_BOOKABLE"
    assert client.get(seats_url).json()["seats"][0]["status"] == "free"


def test_seat_from_another_room_returns_422(client, add_film, add_screening, at):  # UC4-A5
    film_id = add_film("Nocny Pociąg")
    start_time = at("2026-11-23", 18)
    screening_id = add_screening(film_id, start_time=start_time, room_id=1)
    other_screening_id = add_screening(film_id, start_time=start_time, room_id=2)
    seats_url = f"/screenings/{screening_id}/seats"
    other_seats_url = f"/screenings/{other_screening_id}/seats"
    other_seat = client.get(other_seats_url).json()["seats"][0]

    response = client.post(
        "/reservations",
        json={
            "screeningId": screening_id,
            "seatIds": [other_seat["seat_id"]],
            "name": "Jan Kowalski",
            "email": "jan@example.com",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "SEAT_WRONG_ROOM"
    assert all(seat["status"] == "free" for seat in client.get(seats_url).json()["seats"])
    assert client.get(other_seats_url).json()["seats"][0]["status"] == "free"


def test_concurrent_requests_for_same_seat_have_one_winner(
    client, add_film, add_screening, at
):  # UC4-A6
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    seats_url = f"/screenings/{screening_id}/seats"
    seat = client.get(seats_url).json()["seats"][0]
    assert seat["status"] == "free"
    request_start = Barrier(2, timeout=5)

    def reserve(email):
        request_start.wait()
        return client.post(
            "/reservations",
            json={
                "screeningId": screening_id,
                "seatIds": [seat["seat_id"]],
                "name": "Jan Kowalski",
                "email": email,
            },
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(reserve, ("jan@example.com", "anna@example.com")))

    created, conflict = sorted(responses, key=lambda response: response.status_code)
    assert created.status_code == 201
    assert created.json()["code"]
    assert conflict.status_code == 409
    assert conflict.json()["detail"] == "SEAT_TAKEN"
    assert client.get(seats_url).json()["seats"][0]["status"] == "taken"


def test_second_seat_error_rolls_back_whole_reservation(
    client, db_path, clock, add_film, add_screening, at
):  # UC4-BR4.6
    film_id = add_film("Nocny Pociąg")
    start_time = at("2026-11-23", 18)
    screening_id = add_screening(film_id, start_time=start_time, room_id=1)
    other_screening_id = add_screening(film_id, start_time=start_time, room_id=2)
    seats_url = f"/screenings/{screening_id}/seats"
    first_seat = client.get(seats_url).json()["seats"][0]
    wrong_seat = client.get(f"/screenings/{other_screening_id}/seats").json()["seats"][0]
    assert first_seat["status"] == "free"

    response = client.post(
        "/reservations",
        json={
            "screeningId": screening_id,
            "seatIds": [first_seat["seat_id"], wrong_seat["seat_id"]],
            "name": "Jan Kowalski",
            "email": "jan@example.com",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "SEAT_WRONG_ROOM"
    assert client.get(seats_url).json()["seats"][0]["status"] == "free"
    with closing(connect(db_path, "owner", clock)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM reservation_seats").fetchone()[0] == 0


def test_get_existing_reservation_by_code(client, add_film, add_screening, at):  # UC5-M
    title = "Nocny Pociąg"
    film_id = add_film(title)
    start_time = at("2026-11-23", 18)
    screening_id = add_screening(film_id, start_time=start_time)
    seats = client.get(f"/screenings/{screening_id}/seats").json()["seats"][:2]
    created = client.post(
        "/reservations",
        json={
            "screeningId": screening_id,
            "seatIds": [seat["seat_id"] for seat in reversed(seats)],
            "name": "Jan Kowalski",
            "email": "jan@example.com",
        },
    )
    assert created.status_code == 201
    code = created.json()["code"]

    response = client.get(f"/reservations/{code.lower()}")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == code
    assert body["film_title"] == title
    assert body["screening_id"] == screening_id
    assert body["start_time"] == start_time
    assert body["status"] == "active"
    assert body["seats"] == [
        {key: seat[key] for key in ("seat_id", "row_no", "seat_no")} for seat in seats
    ]


@pytest.mark.parametrize("unknown_code", ["AAAAAAAAAAAAAAAAAAAAAAAAAA", "!" * 26])
def test_unknown_reservation_code_returns_404(
    client, add_film, add_screening, add_reservation, at, unknown_code
):  # UC5-A1
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    add_reservation(screening_id, seats=[(1, 1)])

    response = client.get(f"/reservations/{unknown_code}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Reservation not found"


@pytest.mark.parametrize("use_compact_code", [True, False], ids=["compact", "legacy-uuid"])
def test_cancelled_reservation_is_still_visible(
    client, add_film, add_screening, add_reservation, at, use_compact_code
):  # UC5-A2
    title = "Nocny Pociąg"
    film_id = add_film(title)
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    reservation_id = add_reservation(screening_id, seats=[(1, 3)], status="cancelled")
    code = encode_reservation_code(reservation_id) if use_compact_code else reservation_id

    response = client.get(f"/reservations/{code}")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == code
    assert body["film_title"] == title
    assert body["screening_id"] == screening_id
    assert body["status"] == "cancelled"
    assert [(seat["row_no"], seat["seat_no"]) for seat in body["seats"]] == [(1, 3)]
