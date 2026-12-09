"""UC9: zarządzanie seansami, POST/PUT/DELETE /admin/screenings."""

from datetime import UTC, datetime

import pytest

from app.db.connection import connect


def iso(day: str, hour: int, minute: int = 0) -> str:
    """iso("2026-11-23", 18) -> "2026-11-23T18:00:00+00:00"."""
    return f"{day}T{hour:02d}:{minute:02d}:00Z"


def payload(film_id: int, start: str, room_id: int = 1, price_grosze: int = 2500) -> dict:
    """Tworzy payload JSON dla POST/PUT /admin/screenings."""
    return {
        "filmId": film_id,
        "roomId": room_id,
        "startTime": start,
        "priceGrosze": price_grosze,
    }


@pytest.mark.parametrize("cookie", [None, "admin_session=unknown-session"])
def test_admin_endpoint_without_valid_session_returns_401(client, add_film, cookie):  # UC7-A2
    film_id = add_film("Nocny Pociąg")
    headers = {"Cookie": cookie} if cookie is not None else {}

    res = client.post(
        "/admin/screenings", json=payload(film_id, iso("2026-11-23", 18)), headers=headers
    )

    assert res.status_code == 401
    assert res.json() == {"detail": "UNAUTHORIZED"}


def test_creates_screening_visible_in_schedule(admin_client, add_film):  # UC9-M
    film_id = add_film("Nocny Pociąg")

    res = admin_client.post(
        "/admin/screenings",
        json=payload(film_id, iso("2026-11-23", 18), room_id=2, price_grosze=2299),
    )

    assert res.status_code == 201
    screening_id = res.json()["screening_id"]
    listing = admin_client.get("/screenings", params={"date": "2026-11-23"}).json()
    assert [(i["screening_id"], i["room_id"], i["base_price_grosze"]) for i in listing] == [
        (screening_id, 2, 2299)
    ]


def test_end_time_includes_film_duration_and_room_buffer(
    admin_client, db_path, clock, add_film
):  # UC9-BR9.1
    film_id = add_film("Nocny Pociąg")

    res = admin_client.post(
        "/admin/screenings", json=payload(film_id, iso("2026-11-23", 18), room_id=1)
    )

    conn = connect(db_path, "owner", clock)
    try:
        row = conn.execute(
            "SELECT start_time, end_time FROM screenings WHERE id = ?",
            (res.json()["screening_id"],),
        ).fetchone()
    finally:
        conn.close()
    assert row["end_time"] - row["start_time"] == (100 + 20) * 60  # Sala 1: przerwa 20 min


@pytest.mark.parametrize(
    "start",
    [iso("2026-11-23", 18), iso("2026-11-23", 18, 30), iso("2026-11-23", 17)],
    ids=["identyczny termin", "start w trakcie innego seansu", "koniec w trakcie innego seansu"],
)
def test_overlapping_screening_in_the_same_room_returns_409(
    admin_client, add_film, add_screening, at, start
):  # UC9-A1a, UC9-A1b
    film_id = add_film("Nocny Pociąg")  # 100 min seans + 20 min przerwy = 120 min
    add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)  # 18:00-20:00

    res = admin_client.post("/admin/screenings", json=payload(film_id, start))

    assert res.status_code == 409
    assert res.json()["detail"] == "SCREENING_OVERLAP"


def test_screening_starting_right_after_cleaning_buffer_is_allowed(
    admin_client, add_film, add_screening, at
):  # UC9-A1c
    film_id = add_film("Nocny Pociąg")
    add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)  # kończy się 20:00

    res = admin_client.post("/admin/screenings", json=payload(film_id, iso("2026-11-23", 20)))

    assert res.status_code == 201


def test_same_time_in_another_room_is_allowed(admin_client, add_film, add_screening, at):  # UC9-A1d
    film_id = add_film("Nocny Pociąg")
    add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)

    res = admin_client.post(
        "/admin/screenings", json=payload(film_id, iso("2026-11-23", 18), room_id=2)
    )

    assert res.status_code == 201


@pytest.mark.parametrize(
    "start",
    ["2026-11-22T11:00:00Z", "2026-11-22T12:00:00Z"],
    ids=["przed teraz", "dokładnie teraz"],  # teraz = 12:00 UTC (conftest)
)
def test_screening_in_the_past_returns_422(admin_client, add_film, start):  # UC9-A2
    film_id = add_film("Nocny Pociąg")

    res = admin_client.post("/admin/screenings", json=payload(film_id, start))

    assert res.status_code == 422
    assert res.json()["detail"] == "SCREENING_IN_PAST"


def test_nonexistent_film_returns_404(admin_client):  # UC9-A3
    res = admin_client.post("/admin/screenings", json=payload(9999, iso("2026-11-23", 18)))

    assert res.status_code == 404
    assert res.json()["detail"] == "FILM_NOT_FOUND"


def test_nonexistent_room_returns_404(admin_client, add_film):  # UC9-A3
    film_id = add_film("Nocny Pociąg")

    res = admin_client.post(
        "/admin/screenings", json=payload(film_id, iso("2026-11-23", 18), room_id=9999)
    )

    assert res.status_code == 404
    assert res.json()["detail"] == "ROOM_NOT_FOUND"


def test_deleted_film_returns_404(admin_client, db_path, clock, add_film):  # UC9-A3
    film_id = add_film("Nocny Pociąg")
    conn = connect(db_path, "owner", clock)
    try:
        conn.execute("UPDATE films SET deleted_at = ? WHERE id = ?", (int(clock()), film_id))
    finally:
        conn.close()

    res = admin_client.post("/admin/screenings", json=payload(film_id, iso("2026-11-23", 18)))

    assert res.status_code == 404
    assert res.json()["detail"] == "FILM_DELETED"


@pytest.mark.parametrize("price", [0, -100])
def test_non_positive_price_returns_400(admin_client, add_film, price):  # UC9-A4
    film_id = add_film("Nocny Pociąg")

    res = admin_client.post(
        "/admin/screenings", json=payload(film_id, iso("2026-11-23", 18), price_grosze=price)
    )

    assert res.status_code == 400
    assert res.json()["detail"] == "VALIDATION"


def test_start_time_without_timezone_is_rejected(admin_client, add_film):  # konwencja UTC
    film_id = add_film("Nocny Pociąg")

    res = admin_client.post("/admin/screenings", json=payload(film_id, "2026-11-23T18:00:00"))

    assert res.status_code == 422
    assert res.json()["detail"][0]["loc"] == ["body", "startTime"]


def test_deletes_screening_without_reservations(admin_client, add_film, add_screening, at):  # UC9-M
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))

    res = admin_client.delete(f"/admin/screenings/{screening_id}")

    assert res.status_code == 204
    assert admin_client.get("/screenings", params={"date": "2026-11-23"}).json() == []


def test_delete_nonexistent_screening_returns_404(admin_client):  # UC9-A6
    res = admin_client.delete("/admin/screenings/9999")

    assert res.status_code == 404
    assert res.json()["detail"] == "SCREENING_NOT_FOUND"


def test_delete_screening_with_reservations_returns_409(
    admin_client, add_film, add_screening, add_reservation, at
):  # UC9-A5
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    add_reservation(screening_id, seats=[(1, 1)])

    res = admin_client.delete(f"/admin/screenings/{screening_id}")

    assert res.status_code == 409
    assert res.json()["detail"] == "FOREIGN_KEY"


def test_updates_screening_time_and_price(admin_client, add_film, add_screening, at):  # UC9-M
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))

    res = admin_client.put(
        f"/admin/screenings/{screening_id}",
        json=payload(film_id, iso("2026-11-23", 20), price_grosze=3000),
    )

    assert res.status_code == 200
    [item] = admin_client.get("/screenings", params={"date": "2026-11-23"}).json()
    assert item["screening_id"] == screening_id
    assert item["base_price_grosze"] == 3000
    assert datetime.fromisoformat(item["start_time"]) == datetime(2026, 11, 23, 20, tzinfo=UTC)


def test_screening_may_overlap_its_own_old_slot(
    admin_client, add_film, add_screening, at
):  # UC9-A1
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))  # 18:00-20:00

    res = admin_client.put(
        f"/admin/screenings/{screening_id}", json=payload(film_id, iso("2026-11-23", 19))
    )

    assert res.status_code == 200  # przesunięcie o godzinę nie koliduje z samym sobą


def test_update_causing_overlap_returns_409(admin_client, add_film, add_screening, at):  # UC9-A1
    film_id = add_film("Nocny Pociąg")
    add_screening(film_id, start_time=at("2026-11-23", 14))  # 14:00-16:00
    second = add_screening(film_id, start_time=at("2026-11-23", 18))

    res = admin_client.put(
        f"/admin/screenings/{second}", json=payload(film_id, iso("2026-11-23", 15))
    )

    assert res.status_code == 409
    assert res.json()["detail"] == "SCREENING_OVERLAP"


def test_update_to_the_past_returns_422(admin_client, add_film, add_screening, at):  # UC9-A2
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))

    res = admin_client.put(
        f"/admin/screenings/{screening_id}", json=payload(film_id, "2026-11-22T11:00:00Z")
    )

    assert res.status_code == 422
    assert res.json()["detail"] == "SCREENING_IN_PAST"


def test_update_nonexistent_screening_returns_404(admin_client, add_film):  # UC9-A6
    film_id = add_film("Nocny Pociąg")

    res = admin_client.put("/admin/screenings/9999", json=payload(film_id, iso("2026-11-23", 18)))

    assert res.status_code == 404
    assert res.json()["detail"] == "SCREENING_NOT_FOUND"


def test_changing_room_of_screening_with_active_reservation_returns_409(
    admin_client, add_film, add_screening, add_reservation, at
):  # UC9-A7
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)
    add_reservation(screening_id, seats=[(1, 1)])

    res = admin_client.put(
        f"/admin/screenings/{screening_id}",
        json=payload(film_id, iso("2026-11-23", 18), room_id=2),
    )

    assert res.status_code == 409
    assert res.json()["detail"] == "SCREENING_HAS_RESERVATIONS"
