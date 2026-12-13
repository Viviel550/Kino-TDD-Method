"""UC10: podgląd i usuwanie rezerwacji w panelu administratora"""

import pytest


@pytest.mark.parametrize("cookie", [None, "admin_session=unknown-session"])
@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("get", "/admin/screenings/1/reservations"),
        ("delete", "/admin/reservations/any-code"),
    ],
)
def test_admin_reservations_without_valid_session_returns_401(client, method, url, cookie):
    headers = {"Cookie": cookie} if cookie is not None else {}

    res = client.request(method, url, headers=headers)

    assert res.status_code == 401
    assert res.json() == {"detail": "UNAUTHORIZED"}
