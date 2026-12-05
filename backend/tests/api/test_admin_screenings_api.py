"""UC9: zarządzanie seansami, POST/PUT/DELETE /admin/screenings."""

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


def test_admin_endpoint_without_session_returns_401(client, add_film):  # UC7-A2
    film_id = add_film("Nocny Pociąg")

    res = client.post("/admin/screenings", json=payload(film_id, iso("2026-11-23", 18)))

    assert res.status_code == 401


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
