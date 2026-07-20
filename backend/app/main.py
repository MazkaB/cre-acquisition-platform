"""FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.agents import router as agents_router
from app.api.auth import router as auth_router
from app.api.crm import router as crm_router
from app.api.maps import router as maps_router
from app.api.owners import router as owners_router
from app.api.outreach import campaigns_router, router as outreach_router
from app.api.properties import router as properties_router
from app.api.property_extras import (
    compare_router,
    favorites_router,
    notes_router,
    saved_searches_router,
)
from app.api.reports import router as reports_router
from app.api.settings import router as settings_router
from app.config import settings
from app.utils.logging import configure_logging, log


# Global rate limiter — keyed by client IP.
# Default: 1000 requests/hour/IP applies to ALL routes.
# Per-route stricter limits can be added via @limiter.limit("...") decorators
# (requires the route handler to accept a `request: Request` arg).
limiter = Limiter(key_func=get_remote_address, default_limits=["1000 per hour"])


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add standard security headers to every response."""

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )
        # Basic CSP — allow inline (Tailwind needs style-src 'unsafe-inline')
        # and images from OSM tiles.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data: https://*.tile.openstreetmap.org https://*.openstreetmap.de; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-eval' 'unsafe-inline'; "
            "connect-src 'self' http://localhost:8000 http://127.0.0.1:8000"
        )
        if not settings.is_dev:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    log.info("app.start", env=settings.environment, model=settings.gemini_model)

    # Fail-closed guard: refuse to start production with default secrets
    # or with auth disabled.
    if not settings.is_dev:
        if settings.secret_key == "dev-secret-change-me":
            raise RuntimeError("SECRET_KEY must be changed in non-dev environments")
        if settings.api_token == "local-dev-token":
            raise RuntimeError("API_TOKEN must be changed in non-dev environments")
        if settings.auth_disabled:
            raise RuntimeError("AUTH_DISABLED=true must not be set in non-dev environments")
    if settings.auth_disabled:
        log.warning("app.auth_disabled", reason="AUTH_DISABLED=true is set")

    # Seed BYOK default settings on startup (safe — skips existing).
    try:
        from app.db.session import SessionLocal
        from app.services.settings_service import seed_defaults

        db = SessionLocal()
        try:
            seed_defaults(db)
        finally:
            db.close()
    except Exception as exc:
        log.warning("settings.seed_skipped", error=str(exc)[:200])

    # Scheduler is optional; only start if Postgres (not in SQLite test mode)
    if not settings.database_url.startswith("sqlite"):
        try:
            from app.services.scheduler import start_scheduler
            start_scheduler()
        except Exception as exc:
            log.warning("scheduler.disabled", error=str(exc))
    else:
        log.info("scheduler.skipped", reason="sqlite test mode")
    yield
    if not settings.database_url.startswith("sqlite"):
        try:
            from app.services.scheduler import stop_scheduler
            stop_scheduler()
        except Exception:
            pass
    log.info("app.stop")


app = FastAPI(
    title="CRE Acquisition Platform API",
    description="AI Multi-Agent Commercial Real Estate Acquisition Platform — local v1",
    version="1.0.0",
    lifespan=lifespan,
)

# Wire up rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost:3002",
        "http://127.0.0.1:3002",
        "http://localhost:3003",
        "http://127.0.0.1:3003",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


PREFIX = "/api/v1"


@app.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


app.include_router(auth_router, prefix=PREFIX)
app.include_router(properties_router, prefix=PREFIX)
app.include_router(owners_router, prefix=PREFIX)
app.include_router(outreach_router, prefix=PREFIX)
app.include_router(campaigns_router, prefix=PREFIX)
app.include_router(crm_router, prefix=PREFIX)
app.include_router(agents_router, prefix=PREFIX)
app.include_router(maps_router, prefix=PREFIX)
app.include_router(reports_router, prefix=PREFIX)
app.include_router(settings_router, prefix=PREFIX)
app.include_router(notes_router, prefix=PREFIX)
app.include_router(favorites_router, prefix=PREFIX)
app.include_router(compare_router, prefix=PREFIX)
app.include_router(saved_searches_router, prefix=PREFIX)
