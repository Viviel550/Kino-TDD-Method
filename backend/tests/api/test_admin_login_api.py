from contextlib import closing
from hashlib import sha256

from app.db.connection import connect


def test_admin_login_creates_session_for_uc9(
    https_client, admin_credentials, db_path, clock, add_film
):  # UC7-M
    response = https_client.post("/admin/login", json=admin_credentials)

    assert response.status_code == 200
    token = response.cookies["admin_session"]
    cookie = response.headers["set-cookie"].lower()
    assert all(flag in cookie for flag in ("httponly", "secure", "samesite=strict", "path=/admin"))
    with closing(connect(db_path, "auth", clock)) as conn:
        session = conn.execute("SELECT token_hash, expires_at FROM admin_sessions").fetchone()
    assert session["token_hash"] == sha256(token.encode()).hexdigest()
    assert session["expires_at"] > clock()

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
    https_client, admin_credentials, db_path, clock
):  # UC7-A1
    wrong_password = {**admin_credentials, "password": "wrong-password"}
    unknown_account = {**admin_credentials, "username": "unknown-account"}

    for credentials in (wrong_password, unknown_account):
        response = https_client.post("/admin/login", json=credentials)
        assert response.status_code == 401
        assert response.json() == {"detail": "INVALID_CREDENTIALS"}
        assert "set-cookie" not in response.headers

    with closing(connect(db_path, "auth", clock)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM admin_sessions").fetchone()[0] == 0
