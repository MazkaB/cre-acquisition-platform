"""Settings service — Bring Your Own Key (BYOK) layer.

All app configuration (LLM provider, parcel data, SMTP, Twilio, scoring
weights) is stored in the `settings` table. This module provides typed
accessors that read from DB with in-process cache (60s TTL) for hot paths.

For open-source friendliness, defaults are seeded on first run via
`seed_defaults()` — users can then edit via UI/API.
"""
from __future__ import annotations

import json
import time
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.settings import DEFAULT_SETTINGS, Setting
from app.utils.logging import log

# In-process cache: {key: (expires_at, value)}
_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_TTL_SECONDS = 60


def seed_defaults(db: Session, force: bool = False) -> int:
    """Insert default settings rows if not present. Returns count inserted."""
    existing = {s.key for s in db.execute(select(Setting)).scalars().all()}
    inserted = 0
    for d in DEFAULT_SETTINGS:
        if d["key"] in existing and not force:
            continue
        s = Setting(
            key=d["key"],
            category=d.get("category", "general"),
            value=str(d.get("value", "")),
            value_type=d.get("value_type", "string"),
            is_secret=d.get("is_secret", False),
            label=d.get("label"),
            help_text=d.get("help_text"),
            sort_order=d.get("sort_order", 0),
        )
        db.add(s)
        inserted += 1
    if inserted:
        db.commit()
        log.info("settings.seeded", count=inserted)
    return inserted


def _raw_get(db: Session, key: str) -> Optional[Setting]:
    """Bypass cache — direct DB read."""
    return db.execute(select(Setting).where(Setting.key == key)).scalar_one_or_none()


def get(db: Session, key: str, default: Any = None) -> Any:
    """Read a setting value with cache. Coerced to the value_type stored."""
    cached = _CACHE.get(key)
    if cached and cached[0] > time.time():
        return cached[1]
    s = _raw_get(db, key)
    if s is None:
        return default
    v = _coerce(s.value, s.value_type)
    _CACHE[key] = (time.time() + _CACHE_TTL_SECONDS, v)
    return v


def set_value(db: Session, key: str, value: Any) -> None:
    """Write a setting. Invalidates cache."""
    s = _raw_get(db, key)
    if s is None:
        # Auto-create with default type
        s = Setting(key=key, value=str(value), value_type="string")
        db.add(s)
    else:
        s.value = str(value) if not isinstance(value, str) else value
    db.commit()
    _CACHE.pop(key, None)


def get_many(db: Session, category: Optional[str] = None) -> list[Setting]:
    """List all settings, optionally filtered by category. Sorted by sort_order."""
    stmt = select(Setting)
    if category:
        stmt = stmt.where(Setting.category == category)
    stmt = stmt.order_by(Setting.category, Setting.sort_order)
    return list(db.execute(stmt).scalars().all())


def delete_key(db: Session, key: str) -> bool:
    s = _raw_get(db, key)
    if s is None:
        return False
    db.delete(s)
    db.commit()
    _CACHE.pop(key, None)
    return True


def _coerce(raw: str, value_type: str) -> Any:
    """Coerce stored string back to its declared type."""
    if raw is None:
        return None
    if value_type == "int":
        try:
            return int(raw)
        except (ValueError, TypeError):
            return 0
    if value_type == "float":
        try:
            return float(raw)
        except (ValueError, TypeError):
            return 0.0
    if value_type == "bool":
        return str(raw).lower() in ("true", "1", "yes", "on")
    if value_type == "json":
        try:
            return json.loads(raw)
        except (ValueError, TypeError):
            return {}
    return raw  # string / secret


def invalidate_all() -> None:
    _CACHE.clear()


# ----- Convenience accessors used by other modules -----

def llm_config(db: Session) -> dict[str, Any]:
    """Return the resolved LLM config used by agents.llm.

    Resolution order (BYOK):
      1. Settings table (DB) — highest priority, edited by user
      2. Environment variables / .env (fallback)
    """
    provider = get(db, "llm.provider", None)
    if not provider:
        # Fallback to env-based config (Vertex or GEMINI_API_KEY)
        from app.config import settings as app_settings
        if getattr(app_settings, "use_vertex", False) and getattr(app_settings, "vertex_project", ""):
            provider = "vertex"
        elif app_settings.gemini_api_key:
            provider = "gemini"
        else:
            provider = "offline"

    model = get(db, "llm.model", None)
    if not model:
        from app.config import settings as app_settings
        model = app_settings.gemini_model or "gemini-2.5-flash"

    return {
        "provider": provider,
        "model": model,
        "gemini_api_key": get(db, "llm.gemini.api_key", "") or _env_gemini_key(),
        "vertex_project": get(db, "llm.vertex.project", "") or _env_vertex_project(),
        "vertex_location": get(db, "llm.vertex.location", "us-central1"),
        "openai_api_key": get(db, "llm.openai.api_key", ""),
        "anthropic_api_key": get(db, "llm.anthropic.api_key", ""),
    }


def _env_gemini_key() -> str:
    from app.config import settings as app_settings
    return app_settings.gemini_api_key or ""


def _env_vertex_project() -> str:
    from app.config import settings as app_settings
    return getattr(app_settings, "vertex_project", "") or ""


def email_config(db: Session) -> dict[str, Any]:
    """Return email provider config for outreach."""
    return {
        "provider": get(db, "email.provider", "csv"),
        "smtp_host": get(db, "email.smtp.host", ""),
        "smtp_port": get(db, "email.smtp.port", 587),
        "smtp_username": get(db, "email.smtp.username", ""),
        "smtp_password": get(db, "email.smtp.password", ""),
        "from_address": get(db, "email.from_address", ""),
        "from_name": get(db, "email.from_name", "Acquisitions Team"),
    }


def parcel_config(db: Session) -> dict[str, Any]:
    return {
        "provider": get(db, "parcel.provider", "osm"),
        "regrid_api_key": get(db, "parcel.regrid.api_key", ""),
        "attom_api_key": get(db, "parcel.attom.api_key", ""),
    }


def voice_config(db: Session) -> dict[str, Any]:
    return {
        "enabled": get(db, "voice.enabled", False),
        "twilio_account_sid": get(db, "twilio.account_sid", ""),
        "twilio_auth_token": get(db, "twilio.auth_token", ""),
        "twilio_from_number": get(db, "twilio.from_number", ""),
    }


def scoring_config(db: Session) -> dict[str, Any]:
    """Return scoring weights + threshold."""
    weights = get(db, "scoring.weights", None) or {
        "traffic": 0.20, "visibility": 0.10, "accessibility": 0.15,
        "corner_value": 0.10, "population": 0.10, "income": 0.10,
        "competition": 0.05, "development": 0.20,
    }
    threshold = get(db, "scoring.threshold", 60)
    return {"weights": weights, "threshold": threshold}


def pipeline_config(db: Session) -> dict[str, Any]:
    return {
        "default_bbox": get(db, "pipeline.default_bbox", "-111.979,33.341,-111.899,33.401"),
        "dnc_scrub": get(db, "pipeline.dnc_scrub", True),
    }
