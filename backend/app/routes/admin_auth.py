from secrets import token_urlsafe

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel

from app.core.auth import ADMIN_SESSION_COOKIE, ADMIN_SESSION_TTL, hash_session_token
from app.core.security import verify_password
from app.db.session import AuthClockDep, AuthConn

router = APIRouter(prefix="/admin", tags=["admin"])

# Hash liczymy również przy nieistniejącym loginie, żeby ograniczyć różnicę w czasie odpowiedzi.
_DUMMY_PASSWORD_HASH = "$2b$12$Qi7htqDJDPxy40Jdk.V6ou.C6iltiuiVAc7LnuTk/6b3DzSCFDrDC"


class AdminLogin(BaseModel):
    username: str
    password: str


@router.post("/login", responses={401: {"description": "Invalid username or password"}})
def login_admin(
    body: AdminLogin, response: Response, conn: AuthConn, clock: AuthClockDep
) -> dict[str, str]:
    """Sprawdza dane logowania i ustawia ciasteczko sesji administratora."""
    account = conn.execute(
        "SELECT id, password_hash FROM admin_accounts WHERE username = ?", (body.username,)
    ).fetchone()
    password_hash = account["password_hash"] if account is not None else _DUMMY_PASSWORD_HASH
    if not verify_password(password_hash, body.password) or account is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="INVALID_CREDENTIALS")

    token = token_urlsafe(32)
    now = int(clock())
    conn.execute(
        "INSERT INTO admin_sessions (token_hash, admin_id, created_at, expires_at) "
        "VALUES (?, ?, ?, ?)",
        (hash_session_token(token), account["id"], now, now + ADMIN_SESSION_TTL),
    )
    response.set_cookie(
        ADMIN_SESSION_COOKIE,
        token,
        max_age=ADMIN_SESSION_TTL,
        path="/admin",
        secure=True,
        httponly=True,
        samesite="strict",
    )
    return {"status": "ok"}
