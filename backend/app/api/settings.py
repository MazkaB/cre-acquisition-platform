"""Settings router — BYOK configuration UI endpoint."""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import AuthDep, DbDep
from app.db.models.settings import Setting
from app.schemas.settings import (
    SettingBulkUpdate,
    SettingOut,
    SettingUpdate,
)
from app.services import settings_service
from app.services.settings_service import seed_defaults

router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[AuthDep])


def _to_out(s: Setting, unmask: bool = False) -> SettingOut:
    value = s.value
    if s.is_secret and not unmask:
        # Show only whether set, not the value
        value = "••••••••" if s.value else ""
    return SettingOut(
        id=s.id,
        key=s.key,
        category=s.category,
        value=value,
        value_type=s.value_type,
        is_secret=s.is_secret,
        label=s.label,
        help_text=s.help_text,
        sort_order=s.sort_order,
        updated_at=s.updated_at,
    )


@router.get("")
def list_settings(
    category: Optional[str] = None,
    unmask: bool = False,
    db: Session = DbDep,
):
    """List all settings (defaults seeded on first call). Secrets masked unless unmask=true."""
    seed_defaults(db)
    rows = settings_service.get_many(db, category=category)
    return [_to_out(s, unmask=unmask) for s in rows]


@router.get("/{key}")
def get_setting(key: str, unmask: bool = False, db: Session = DbDep):
    seed_defaults(db)
    s = db.execute(select(Setting).where(Setting.key == key)).scalar_one_or_none()
    if not s:
        raise HTTPException(404, f"Setting '{key}' not found")
    return _to_out(s, unmask=unmask)


@router.put("/{key}", response_model=SettingOut)
def update_setting(key: str, body: SettingUpdate, unmask: bool = True, db: Session = DbDep):
    seed_defaults(db)
    s = db.execute(select(Setting).where(Setting.key == key)).scalar_one_or_none()
    if not s:
        raise HTTPException(404, f"Setting '{key}' not found")
    s.value = body.value
    db.add(s)
    db.commit()
    db.refresh(s)
    settings_service.invalidate_all()
    return _to_out(s, unmask=unmask)


@router.post("/bulk")
def update_bulk(body: SettingBulkUpdate, db: Session = DbDep):
    """Bulk update multiple settings at once (used by the Settings page form)."""
    seed_defaults(db)
    updated = 0
    for key, value in body.updates.items():
        s = db.execute(select(Setting).where(Setting.key == key)).scalar_one_or_none()
        if s is None:
            continue
        # Skip if value is the masked placeholder (means user didn't change it)
        if s.is_secret and value == "••••••••":
            continue
        s.value = value
        db.add(s)
        updated += 1
    db.commit()
    settings_service.invalidate_all()
    return {"updated": updated}


@router.post("/seed")
def reseed_defaults(db: Session = DbDep):
    """Re-seed any missing default settings (safe to call repeatedly)."""
    n = seed_defaults(db)
    return {"seeded": n}


@router.get("/summary/llm")
def llm_summary(db: Session = DbDep):
    """Quick summary of LLM config — for UI status indicator."""
    seed_defaults(db)
    cfg = settings_service.llm_config(db)
    return {
        "provider": cfg["provider"],
        "model": cfg["model"],
        "has_key": bool(
            cfg.get("gemini_api_key")
            or cfg.get("vertex_project")
            or cfg.get("openai_api_key")
            or cfg.get("anthropic_api_key")
        ),
    }
