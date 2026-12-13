from hashlib import sha256
from typing import Annotated

from fastapi import Cookie, HTTPException, status

from app.db.session import AuthClockDep, AuthConn

ADMIN_SESSION_COOKIE = "admin_session"
ADMIN_SESSION_TTL = 8 * 60 * 60


def hash_session_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def require_admin(
    conn: AuthConn,
    clock: AuthClockDep,
    token: Annotated[str | None, Cookie(alias=ADMIN_SESSION_COOKIE)] = None,
) -> None:
    """Wymaga aktywnej sesji administratora."""
    if token:
        session = conn.execute(
            "SELECT 1 FROM admin_sessions WHERE token_hash = ? AND expires_at > ?",
            (hash_session_token(token), int(clock())),
        ).fetchone()
        if session is not None:
            return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="UNAUTHORIZED")
