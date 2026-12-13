from contextlib import closing
from hashlib import sha256

from app.db.connection import connect


def test_admin_login_creates_session_for_uc9(
    https_client, admin_credentials, db_path, auth_clock, add_film
):  # UC7-M
    response = https_client.post("/admin/login", json=admin_credentials)

    assert response.status_code == 200
    token = response.cookies["admin_session"]
    cookie = response.headers["set-cookie"].lower()
    assert all(flag in cookie for flag in ("httponly", "secure", "samesite=strict", "path=/admin"))
    with closing(connect(db_path, "auth", auth_clock)) as conn:
        session = conn.execute("SELECT token_hash, expires_at FROM admin_sessions").fetchone()
    assert session["token_hash"] == sha256(token.encode()).hexdigest()
    assert session["expires_at"] > auth_clock()

    film_id = add_film("Nocny Pociąg")
    created = https_client.post(
        "/admin/screenings",
        json={
            "filmId": film_id,
            "roomId": 1,
            "startTime": "2026-11-23T18:00:00Z",
            "priceGrosze": 2500,
        },
    )
    assert created.status_code == 201


def test_invalid_credentials_return_the_same_401(
    https_client, admin_credentials, db_path, auth_clock
):  # UC7-A1
    wrong_password = {**admin_credentials, "password": "wrong-password"}
    unknown_account = {**admin_credentials, "username": "unknown-account"}

    for credentials in (wrong_password, unknown_account):
        response = https_client.post("/admin/login", json=credentials)
        assert response.status_code == 401
        assert response.json() == {"detail": "INVALID_CREDENTIALS"}
        assert "set-cookie" not in response.headers

    with closing(connect(db_path, "auth", auth_clock)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM admin_sessions").fetchone()[0] == 0


def test_expired_admin_session_returns_401(
    admin_client, db_path, auth_clock, add_screening, add_film, at
):  # UC7-A3
    film_id = add_film("Nocny Pociąg")
    screening_id = add_screening(film_id, start_time=at("2026-11-23", 18))
    with closing(connect(db_path, "auth", auth_clock)) as conn:
        expires_at = conn.execute("SELECT expires_at FROM admin_sessions").fetchone()[0]
    auth_clock.advance(expires_at - auth_clock())

    response = admin_client.delete(f"/admin/screenings/{screening_id}")

    assert response.status_code == 401
    assert response.json() == {"detail": "UNAUTHORIZED"}
    assert admin_client.get(f"/screenings/{screening_id}/seats").status_code == 200
