from app.core.ids import encode_reservation_code


def test_cancel_active_reservation_at_cutoff(
    client, add_film, add_screening, add_reservation, at, clock
):  # UC6-M, BR6.1
    film_id = add_film("Nocny Pociąg")
    start_time = at("2026-11-23", 18)
    screening_id = add_screening(film_id, start_time=start_time)
    reservation_id = add_reservation(screening_id, seats=[(1, 1)])
    code = encode_reservation_code(reservation_id).lower()
    clock.advance(start_time - 30 * 60 - clock())
    url = f"/reservations/{code}"

    response = client.delete(url)

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(url).json()["status"] == "cancelled"


def test_cancel_reservation_twice_returns_409(
    client, add_film, add_screening, add_reservation, at
):  # UC6-A2
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    reservation_id = add_reservation(screening_id, seats=[(1, 1)])
    url = f"/reservations/{reservation_id}"

    assert client.delete(url).status_code == 204
    response = client.delete(url)

    assert response.status_code == 409
    assert response.json()["detail"] == "RESERVATION_NOT_ACTIVE"
    assert client.get(url).json()["status"] == "cancelled"


def test_cancel_unknown_reservation_returns_404(
    client, add_film, add_screening, add_reservation, at
):  # UC6-A1
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    reservation_id = add_reservation(screening_id, seats=[(1, 1)])

    for code in ("invalid-code", "A" * 26):
        response = client.delete(f"/reservations/{code}")
        assert response.status_code == 404
        assert response.json()["detail"] == "Reservation not found"

    assert client.get(f"/reservations/{reservation_id}").json()["status"] == "active"
