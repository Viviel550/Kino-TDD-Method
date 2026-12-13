from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.core.clock import FakeClock
from app.core.ids import uuid7
from app.db.connection import connect
from app.db.init_db import create_admin, init_database
from app.db.session import get_auth_clock, get_clock
from app.main import create_app

# Ustalone "teraz" we wszystkich testach: 2026-11-22 12:00 UTC.
NOW = datetime(2026, 11, 22, 12, 0, tzinfo=UTC)


@pytest.fixture
def clock():
    return FakeClock(NOW.timestamp())


@pytest.fixture
def auth_clock():
    return FakeClock(NOW.timestamp())


@pytest.fixture
def db_path(tmp_path, clock):
    """Świeża baza (schemat + dane stałe: gatunki, sale, miejsca) w pliku tymczasowym."""
    path = tmp_path / "test.db"
    init_database(path, clock)
    return path


@pytest.fixture
def client(db_path, clock, auth_clock, monkeypatch):
    """Klient API na bazie testowej i zegarze testowym."""
    monkeypatch.setenv("CINEMA_DB_PATH", str(db_path))
    app = create_app()
    app.dependency_overrides[get_clock] = lambda: clock
    app.dependency_overrides[get_auth_clock] = lambda: auth_clock
    return TestClient(app)


@pytest.fixture
def at():
    """at("2026-11-23", 18) -> unix epoch (UTC) dla 23.11.2026 18:00 UTC."""

    def _at(day, hour, minute=0):
        moment = datetime.fromisoformat(f"{day}T{hour:02d}:{minute:02d}:00+00:00")
        return int(moment.timestamp())

    return _at


@pytest.fixture
def add_film(db_path, clock):
    """Dodaje film (rola owner) i zwraca jego id. Gatunki podaje się po nazwie, np. "Dramat"."""

    def _add_film(title, duration_min=100, genres=(), description=None, trailer_url=None):
        conn = connect(db_path, "owner", clock)
        try:
            cur = conn.execute(
                "INSERT INTO films (title, description, duration_min, age_rating, trailer_url) "
                "VALUES (?, ?, ?, ?, ?)",
                (title, description, duration_min, 12, trailer_url),
            )
            film_id = cur.lastrowid
            for name in genres:
                conn.execute(
                    "INSERT INTO film_genres (film_id, genre_id) "
                    "SELECT ?, id FROM genres WHERE name = ?",
                    (film_id, name),
                )
            return film_id
        finally:
            conn.close()

    return _add_film


@pytest.fixture
def add_screening(db_path, clock):
    """Dodaje seans (rola owner) i zwraca jego id. end_time liczy z czasu filmu i przerwy sali."""

    def _add_screening(film_id, start_time, room_id=1, price_grosze=2500):
        conn = connect(db_path, "owner", clock)
        try:
            row = conn.execute(
                "SELECT f.duration_min + r.cleaning_buffer_min AS total_min "
                "FROM films f, rooms r WHERE f.id = ? AND r.id = ?",
                (film_id, room_id),
            ).fetchone()
            end_time = start_time + row["total_min"] * 60
            cur = conn.execute(
                "INSERT INTO screenings (film_id, room_id, start_time, end_time, "
                "base_price_grosze) VALUES (?, ?, ?, ?, ?)",
                (film_id, room_id, start_time, end_time, price_grosze),
            )
            return cur.lastrowid
        finally:
            conn.close()

    return _add_screening


@pytest.fixture
def add_reservation(db_path, clock):
    """Dodaje rezerwację (rola owner) na podane miejsca i zwraca jej id (kod rezerwacji).

    Miejsca podaje się jako pary (rząd, numer), np. [(1, 1), (1, 2)]. Z status="cancelled"
    rezerwacja jest najpierw aktywna, a potem anulowana, jak w prawdziwym przebiegu."""

    def _add_reservation(screening_id, seats, status="active"):
        reservation_id = uuid7(clock())
        conn = connect(db_path, "owner", clock)
        try:
            conn.execute(
                "INSERT INTO reservations (id, screening_id, customer_name, email, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (reservation_id, screening_id, "Jan Kowalski", "jan@example.com", int(clock())),
            )
            for row_no, seat_no in seats:
                conn.execute(
                    "INSERT INTO reservation_seats (reservation_id, screening_id, seat_id) "
                    "SELECT ?, sc.id, st.id FROM screenings sc "
                    "JOIN seats st ON st.room_id = sc.room_id "
                    "WHERE sc.id = ? AND st.row_no = ? AND st.seat_no = ?",
                    (reservation_id, screening_id, row_no, seat_no),
                )
            if status == "cancelled":
                conn.execute(
                    "UPDATE reservations SET status = 'cancelled', cancelled_at = ? WHERE id = ?",
                    (int(clock()), reservation_id),
                )
            return reservation_id
        finally:
            conn.close()

    return _add_reservation


@pytest.fixture
def admin_credentials(db_path, clock):
    credentials = {"username": "cinema-admin", "password": "test-admin-password"}
    create_admin(
        db_path, credentials["username"], "admin@example.com", credentials["password"], clock
    )
    return credentials


@pytest.fixture
def https_client(client):
    return TestClient(client.app, base_url="https://testserver")


@pytest.fixture
def admin_client(https_client, admin_credentials):
    """Klient zalogowany przez publiczny endpoint logowania administratora."""
    response = https_client.post("/admin/login", json=admin_credentials)
    assert response.status_code == 200
    return https_client
