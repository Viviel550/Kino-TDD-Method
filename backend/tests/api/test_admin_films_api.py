"""UC8: zarządzanie filmami, POST/PUT/DELETE /admin/films."""

import pytest

from app.db.connection import connect


def payload(title: str = "Nocny Pociąg", **overrides) -> dict:
    """Payload JSON dla POST/PUT /admin/films."""
    body = {
        "title": title,
        "description": "Thriller o pociągu, który jeździ nocą.",
        "durationMin": 153,
        "ageRating": 12,
        "trailerUrl": "https://example.com/nocny-pociag.mp4",
        "genres": ["Thriller", "Dramat"],
    }
    body.update(overrides)
    return body


def count_films(db_path, clock) -> int:
    conn = connect(db_path, "owner", clock)
    try:
        return conn.execute("SELECT COUNT(*) FROM films").fetchone()[0]
    finally:
        conn.close()


@pytest.mark.parametrize("cookie", [None, "admin_session=unknown-session"])
@pytest.mark.parametrize("method", ["post", "put", "delete"])
def test_admin_films_without_valid_session_returns_401(client, add_film, method, cookie):  # UC7-A2
    film_id = add_film("Nocny Pociąg")
    headers = {"Cookie": cookie} if cookie is not None else {}
    url = "/admin/films" if method == "post" else f"/admin/films/{film_id}"
    kwargs = {} if method == "delete" else {"json": payload()}

    res = getattr(client, method)(url, headers=headers, **kwargs)

    assert res.status_code == 401
    assert res.json() == {"detail": "UNAUTHORIZED"}


def test_created_film_visible_in_details(admin_client):  # UC8-M
    res = admin_client.post("/admin/films", json=payload())

    assert res.status_code == 201
    film_id = res.json()["film_id"]
    details = admin_client.get(f"/films/{film_id}")
    assert details.status_code == 200
    body = details.json()
    assert body["title"] == "Nocny Pociąg"
    assert body["description"] == "Thriller o pociągu, który jeździ nocą."
    assert body["duration_min"] == 153
    assert body["age_rating"] == 12
    assert body["trailer_url"] == "https://example.com/nocny-pociag.mp4"
    assert body["genres"] == ["Dramat", "Thriller"]  # GET sortuje po nazwie
    assert body["screenings"] == []  # nowy film nie ma jeszcze seansów


def test_creates_film_with_optional_fields_omitted(admin_client):  # UC8-M
    res = admin_client.post("/admin/films", json={"title": "Granica Ciszy", "durationMin": 94})

    assert res.status_code == 201
    body = admin_client.get(f"/films/{res.json()['film_id']}").json()
    assert body["description"] is None
    assert body["trailer_url"] is None
    assert body["age_rating"] == 0
    assert body["genres"] == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"durationMin": 0},
        {"durationMin": -100},
        {"title": ""},
        {"title": "   "},
        {"ageRating": -1},
        {"ageRating": 100},
    ],
    ids=[
        "czas 0",
        "czas ujemny",
        "pusty tytuł",
        "tytuł z samych spacji",
        "wiek ujemny",
        "wiek powyżej 18",
    ],
)
def test_invalid_film_data_returns_400(admin_client, db_path, clock, overrides):  # UC8-A1, BR8.1
    res = admin_client.post("/admin/films", json=payload(**overrides))

    assert res.status_code == 400
    assert res.json()["detail"] == "VALIDATION"
    assert count_films(db_path, clock) == 0  # żaden film nie został dodany


def test_missing_required_field_is_rejected(admin_client):  # walidacja FastAPI
    res = admin_client.post("/admin/films", json={"title": "Nocny Pociąg"})

    assert res.status_code == 422
    assert res.json()["detail"][0]["loc"] == ["body", "durationMin"]


def test_unknown_genre_returns_400_and_saves_nothing(admin_client, db_path, clock):  # UC8-A1
    res = admin_client.post("admin/films", json=payload(genres=["Dramat", "Nieistniejący"]))

    assert res.status_code == 400
    assert res.json()["detail"] == "UNKNOWN_GENRE"
    assert count_films(db_path, clock) == 0  # film wycofany razem z gatunkami


def test_updates_films_and_replaces_genres(admin_client, add_film):  # UC8-M
    film_id = add_film("Nocny Pociąg", genres=["Thriller, Dramat"])

    res = admin_client.put(
        f"/admin/films/{film_id}",
        json=payload(
            "Nocny Pociąg 2", description="Nocny pociąg powraca", durationMin=124, genres=["Horror"]
        ),
    )

    assert res.status_code == 200
    assert res.json() == {"film_id": film_id}
    body = admin_client.get(f"/films/{film_id}").json()
    assert body["title"] == "Nocny Pociąg 2"
    assert body["description"] == "Nocny pociąg powraca"
    assert body["duration_min"] == 124
    assert body["genres"] == ["Horror"]  # stare gatunki zastąpione, nie dopisane


def test_update_with_invalid_data_returns_400_and_keeps_film(admin_client, add_film):  # UC8-A1
    film_id = add_film("Nocny Pociąg", duration_min=100, genres=["Thriller"])

    res = admin_client.put(
        f"/admin/films/{film_id}", json=payload("Zmieniony", durationMin=-10, genres=["Dramat"])
    )

    assert res.status_code == 400
    assert res.json()["detail"] == "VALIDATION"
    body = admin_client.get(f"/films/{film_id}").json()
    assert (body["title"], body["duration_min"], body["genres"]) == (
        "Nocny Pociąg",
        100,
        ["Thriller"],
    )


def test_changing_duration_with_upcoming_screening_returns_409(
    admin_client, add_film, add_screening, at
):  # UC8-A3
    film_id = add_film("Nocny Pociąg", duration_min=100)
    add_screening(film_id, start_time=at("2026-11-23", 18))

    res = admin_client.put(f"/admin/films/{film_id}", json=payload(durationMin=150))

    assert res.status_code == 409
    assert res.json()["detail"] == "FILM_HAS_FUTURE_SCREENINGS"
    assert admin_client.get(f"/films/{film_id}").json()["duration_min"] == 100


def test_other_fields_may_change_with_upcoming_screening(
    admin_client, add_film, add_screening, at
):  # UC8-M
    film_id = add_film("Nocny Pociąg", duration_min=100)
    add_screening(film_id, start_time=at("2026-11-23", 18))

    res = admin_client.put(f"/admin/films/{film_id}", json=payload("Nowy tytuł", durationMin=100))

    assert res.status_code == 200
    assert admin_client.get(f"/films/{film_id}").json()["title"] == "Nowy tytuł"


def test_update_nonexistent_film_returns_404(admin_client):  # UC8-A2
    res = admin_client.put("/admin/films/9999", json=payload())

    assert res.status_code == 404
    assert res.json()["detail"] == "FILM_NOT_FOUND"


def test_deletes_film_and_hides_it_from_guests(admin_client, add_film):  # UC8-M
    film_id = add_film("Nocny Pociąg")

    res = admin_client.delete(f"/admin/films/{film_id}")

    assert res.status_code == 204
    assert res.content == b""
    assert admin_client.get(f"/films/{film_id}").status_code == 404


def test_deleting_film_removes_its_screenings_without_reservations_from_schedule(
    admin_client, add_film, add_screening, at
):  # UC8-M, BR8.2
    film_id = add_film("Nocny Pociąg")
    add_screening(film_id, start_time=at("2026-11-23", 18))
    assert len(admin_client.get("/screenings", params={"date": "2026-11-23"}).json()) == 1

    res = admin_client.delete(f"/admin/films/{film_id}")

    assert res.status_code == 204
    assert admin_client.get("/screenings", params={"date": "2026-11-23"}).json() == []


def test_update_deleted_film_returns_404(admin_client, add_film):  # UC8-A2
    film_id = add_film("Nocny Pociąg")
    assert admin_client.delete(f"/admin/films/{film_id}").status_code == 204

    res = admin_client.put(f"/admin/films/{film_id}", json=payload())

    assert res.status_code == 404
    assert res.json()["detail"] == "FILM_DELETED"


def test_delete_nonexistent_film_returns_404(admin_client):  # UC8-A2
    res = admin_client.delete("/admin/films/9999")

    assert res.status_code == 404
    assert res.json()["detail"] == "FILM_NOT_FOUND"


def test_delete_film_twice_returns_404(admin_client, add_film):  # UC8-A2
    film_id = add_film("Nocny Pociąg")
    assert admin_client.delete(f"/admin/films/{film_id}").status_code == 204

    res = admin_client.delete(f"/admin/films/{film_id}")

    assert res.status_code == 404
    assert res.json()["detail"] == "FILM_DELETED"


def test_delete_film_with_active_reservation_returns_409(
    admin_client, add_film, add_screening, add_reservation, at
):  # UC8-A3, BR8.2
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    add_reservation(screening_id, seats=[(1, 1)])

    res = admin_client.delete(f"/admin/films/{film_id}")

    assert res.status_code == 409
    assert res.json()["detail"] == "FILM_HAS_ACTIVE_RESERVATIONS"
    assert admin_client.get(f"/films/{film_id}").status_code == 200  # film nadal widoczny


def test_cancelled_reservation_does_not_block_deletion(
    admin_client, add_film, add_screening, add_reservation, at
):  # UC8-BR8.2
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    add_reservation(screening_id, seats=[(1, 1)], status="cancelled")

    res = admin_client.delete(f"/admin/films/{film_id}")

    assert res.status_code == 204


def test_reservation_for_finished_screening_does_not_block_deletion(
    admin_client, add_film, add_screening, add_reservation, at, clock
):  # UC8-BR8.2 (blokują tylko przyszłe seanse)
    film_id = add_film("Nocny Pociąg")
    start_time = at("2026-11-23", 18)
    screening_id = add_screening(film_id, start_time=start_time)
    add_reservation(screening_id, seats=[(1, 1)])
    clock.advance(start_time - clock() + 1)  # seans już się rozpoczął

    res = admin_client.delete(f"/admin/films/{film_id}")

    print(res.status_code)
    print(res.json())
    assert res.status_code == 204
