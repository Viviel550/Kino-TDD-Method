"""UC3: przeglądanie miejsc GET /screenings/{id}/seats"""


def test_free_room_returns_all_seats_as_free(client, add_film, add_screening, at):  # UC3-M, BR3.1
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)

    res = client.get(f"/screenings/{screening_id}/seats")

    assert res.status_code == 200
    body = res.json()
    assert body["screening_id"] == screening_id
    assert body["bookable"] is True
    seats = body["seats"]
    # Sala 1 z danych stałych ma 10 rzędów po 12 miejsc
    assert {(s["row_no"], s["seat_no"]) for s in seats} == {
        (row, seat) for row in range(1, 11) for seat in range(1, 13)
    }
    assert len(seats) == 120  # żadne miejsce się nie powtarza
    assert {s["status"] for s in seats} == {"free"}
    assert all(set(s) == {"seat_id", "row_no", "seat_no", "status"} for s in seats)


def test_seats_of_active_reservation_are_taken(
    client, add_film, add_screening, add_reservation, at
):  # UC3-BR3.2
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18), room_id=1)
    add_reservation(screening_id, seats=[(1, 1), (1, 2), (5, 7)])

    res = client.get(f"/screenings/{screening_id}/seats")

    assert res.status_code == 200
    seats = res.json()["seats"]
    taken = {(s["row_no"], s["seat_no"]) for s in seats if s["status"] == "taken"}
    assert taken == {(1, 1), (1, 2), (5, 7)}
    assert len(seats) == 120  # pozostałe miejsca nadal są na mapie jako wolne


def test_nonexistent_screening_returns_404(client):  # UC3-A1
    res = client.get("/screenings/9999/seats")
    print("Answer")
    print(res.status_code)
    assert res.status_code == 404
