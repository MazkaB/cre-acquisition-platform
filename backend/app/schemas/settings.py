"""Pydantic schemas for settings + notes + favorites + saved searches."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel

from app.schemas.common import ORMModel


class SettingOut(ORMModel):
    id: uuid.UUID
    key: str
    category: str
    # Masked when is_secret=True and unmask=false
    value: str
    value_type: str
    is_secret: bool
    label: Optional[str] = None
    help_text: Optional[str] = None
    sort_order: int
    updated_at: datetime


class SettingUpdate(BaseModel):
    value: str


class SettingBulkUpdate(BaseModel):
    """Bulk update: {key: value, ...}"""
    updates: dict[str, str]


class PropertyNoteOut(ORMModel):
    id: uuid.UUID
    property_id: uuid.UUID
    kind: str
    status: str
    body: str
    due_at: Optional[datetime] = None
    author: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class PropertyNoteCreate(BaseModel):
    kind: str = "note"  # note | task
    body: str
    status: str = "pending"
    due_at: Optional[datetime] = None


class PropertyNoteUpdate(BaseModel):
    body: Optional[str] = None
    status: Optional[str] = None
    kind: Optional[str] = None
    due_at: Optional[datetime] = None


class PropertyFavoriteOut(ORMModel):
    id: uuid.UUID
    property_id: uuid.UUID
    user_email: str
    created_at: datetime


class SavedSearchOut(ORMModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    filters: dict[str, Any]
    alert_enabled: bool
    last_run_at: Optional[str] = None
    last_match_count: Optional[int] = None
    user_email: str
    created_at: datetime


class SavedSearchCreate(BaseModel):
    name: str
    description: Optional[str] = None
    filters: dict[str, Any]
    alert_enabled: bool = False


class SavedSearchUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    filters: Optional[dict[str, Any]] = None
    alert_enabled: Optional[bool] = None
