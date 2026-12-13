"""UC10: podgląd i usuwanie rezerwacji w panelu administratora"""

import pytest

from app.core.ids import encode_reservation_code


@pytest.mark.parametrize("cookie", [None, "admin_session=unknown-session"])
@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("get", "/admin/screenings/1/reservations"),
        ("delete", "/admin/reservations/any-code"),
    ],
)
def test_admin_reservations_without_valid_session_returns_401(client, method, url, cookie):
    headers = {"Cookie": cookie} if cookie is not None else {}

    res = client.request(method, url, headers=headers)

    assert res.status_code == 401
    assert res.json() == {"detail": "UNAUTHORIZED"}


def test_lists_reservations_of_screening(
    admin_client, add_film, add_screening, add_reservation, at
):  # UC10-M
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)
    other_screening_id = add_screening(film_id, start_time=at("2026-11-23", 22), room_id=2)
    active = add_reservation(screening_id, seats=[(1, 2), (1, 1)])
    cancelled = add_reservation(screening_id, seats=[(3, 1), (3, 2)], status="cancelled")
    add_reservation(other_screening_id, seats=[(1, 1)])

    res = admin_client.get(f"/admin/screenings/{screening_id}/reservations")

    assert res.status_code == 200
    by_code = {item["code"]: item for item in res.json()}
    assert set(by_code) == {encode_reservation_code(active), encode_reservation_code(cancelled)}
    first = by_code[encode_reservation_code(active)]
    assert first["customer_name"] == "Jan Kowalski"
    assert first["email"] == "jan@example.com"
    assert first["status"] == "active"
    assert [(s["row_no"], s["seat_no"]) for s in first["seats"]] == [(1, 1), (1, 2)]
    assert by_code[encode_reservation_code(cancelled)]["status"] == "cancelled"


def test_screening_without_reservations_returns_empty_list(
    admin_client, add_film, add_screening, at
):  # UC10-A1
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))

    res = admin_client.get(f"/admin/screenings/{screening_id}/reservations")

    assert res.status_code == 200
    assert res.json() == []


def test_list_for_nonexistent_screening_returns_404(admin_client):
    res = admin_client.get("/admin/screenings/999/reservations")

    assert res.status_code == 404
    assert res.json()["detail"] == "SCREENING_NOT_FOUND"
