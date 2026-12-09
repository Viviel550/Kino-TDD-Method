from contextlib import closing

from app.core.security import verify_password
from app.db.connection import connect


def test_admin_account_stores_a_password_hash(db_path, clock, admin_credentials):  # UC7-BR7.1
    with closing(connect(db_path, "auth", clock)) as conn:
        row = conn.execute(
            "SELECT password_hash FROM admin_accounts WHERE username = ?",
            (admin_credentials["username"],),
        ).fetchone()

    password_hash = row["password_hash"]
    assert password_hash != admin_credentials["password"]
    assert verify_password(password_hash, admin_credentials["password"])
    assert not verify_password(password_hash, "wrong-password")
