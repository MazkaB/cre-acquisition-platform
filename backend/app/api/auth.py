"""Local-only dev auth router."""
from __future__ import annotations

import hmac

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.api.deps import AuthDep
from app.config import settings

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    token: str | None = None


@router.post("/login")
def login(body: LoginIn):
    """Exchange a configured api_token for the same token (echo).

    In AUTH_DISABLED=true mode we return a synthetic dev token.
    Never echoes the configured token: callers must already know it.
    """
    if settings.auth_disabled:
        # Return a synthetic dev token; backend will accept anything in this mode.
        return {"access_token": "dev-token", "token_type": "bearer", "dev_mode": True}
    # Constant-time check
    if body.token and hmac.compare_digest(body.token, settings.api_token):
        return {"access_token": body.token, "token_type": "bearer"}
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token")


@router.get("/me", dependencies=[AuthDep])
def me():
    return {"user": "dev-user", "role": "admin"}
