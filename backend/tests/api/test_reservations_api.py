import pytest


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
