"""Shared FastAPI dependencies (DB session, dev auth)."""
from __future__ import annotations

import hmac

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_db


def verify_token(authorization: str | None = Header(default=None)) -> str:
    """Token auth.

    Auth is required UNLESS `AUTH_DISABLED=true` is set explicitly in env
    (defaults to False). The `environment=development` flag no longer bypasses
    auth by itself — that was a Critical-severity footgun.

    Token comparison uses `hmac.compare_digest` to avoid timing leaks.
    """
    if settings.auth_disabled:
        return "dev-user"
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid scheme")
    # Constant-time comparison
    if not token or not hmac.compare_digest(token, settings.api_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return "api-user"


def db_session() -> Session:
    """Session dependency (wrapper around get_db for clarity)."""
    yield from get_db()


DbDep = Depends(db_session)
AuthDep = Depends(verify_token)
