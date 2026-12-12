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
