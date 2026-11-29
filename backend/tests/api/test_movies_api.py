"""UC2: podgląd szczegółów filmu, GET /movies/{id}."""

from datetime import UTC, datetime


def test_returns_film_details_with_upcoming_screenings(
    client, add_film, add_screening, at
):  # UC2-M
    film_id = add_film(
        "Nocny Pociąg",
        duration_min=98,
        description="Thriller rozgrywający się w nocnym pociągu.",
        trailer_url="https://example.com/nocny-pociag.mp4",
        genres=["Thriller", "Dramat"],
    )
    # dodane w odwrotnej kolejności niż godziny, żeby sortowanie nie wyszło "przypadkiem"
    later = add_screening(film_id, start_time=at("2026-11-23", 18), price_grosze=2599)
    sooner = add_screening(film_id, start_time=at("2026-11-23", 15))

    res = client.get(f"/movies/{film_id}")

    assert res.status_code == 200
    body = res.json()
    genres = body.pop("genres")
    screenings = body.pop("screenings")
    assert sorted(genres) == ["Dramat", "Thriller"]  # kolejność gatunków nie jest częścią umowy
    assert body == {
        "film_id": film_id,
        "title": "Nocny Pociąg",
        "description": "Thriller rozgrywający się w nocnym pociągu.",
        "duration_min": 98,
        "age_rating": 12,
        "trailer_url": "https://example.com/nocny-pociag.mp4",
    }
    assert [s["screening_id"] for s in screenings] == [sooner, later]  # rosnąco po starcie
    first = screenings[0]
    start_time = datetime.fromisoformat(first.pop("start_time"))
    assert start_time == datetime(2026, 11, 23, 15, 0, tzinfo=UTC)
    assert first == {
        "screening_id": sooner,
        "room_id": 1,
        "room_name": "Sala 1",
        "base_price_grosze": 2500,
    }

def test_nonexistent_film_returns_404(client):  # UC2-A1
    res = client.get("/movies/9999")
 
    assert res.status_code == 404

def test_film_without_screenings_returns_empty_list(client, add_film):  # UC2-A2
    film_id = add_film("Nocny Pociąg", genres=["Thriller"])  # film istnieje, ale bez seansów
 
    res = client.get(f"/movies/{film_id}")
 
    assert res.status_code == 200
    body = res.json()
    assert body["title"] == "Nocny Pociąg"  # szczegóły filmu nadal są zwracane
    assert body["screenings"] == []
 
 
def test_film_with_only_past_screenings_returns_empty_list(
    client, clock, add_film, add_screening, at
):  # UC2-A2, UC1-BR1.1
    film_id = add_film("Nocny Pociąg")
    add_screening(film_id, start_time=at("2026-11-22", 18))
    clock.advance(7 * 3600)  # jest 19:00 UTC: seans już trwa, więc nie jest "nadchodzący"
 
    res = client.get(f"/movies/{film_id}")
 
    assert res.status_code == 200
    assert res.json()["screenings"] == []
 
 
