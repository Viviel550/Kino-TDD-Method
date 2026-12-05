from fastapi import HTTPException, status


def require_admin() -> None:
    """Tymczasowo zawsze 401 (fail-closed). Prawdziwa weryfikacja sesji powstanie w UC7;
    testy UC9 podmieniają tę zależność przez dependency_overrides."""
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="UNAUTHORIZED")
