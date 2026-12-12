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
