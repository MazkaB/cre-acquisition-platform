"""Saved searches — let users persist filter combinations for re-use + alerts."""
from __future__ import annotations

import uuid
from typing import Any, Optional

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, JSONType, TimestampMixin, UUIDPK


class SavedSearch(Base, UUIDPK, TimestampMixin):
    """A named filter (e.g. "Tempe corners > 70 score") for reuse / alerts."""

    __tablename__ = "saved_searches"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Filter spec — same shape as PropertyFilters + bbox/polygon
    filters: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)

    # Alert: notify when new property matches (future enhancement)
    alert_enabled: Mapped[bool] = mapped_column(default=False)
    last_run_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_match_count: Mapped[Optional[int]] = mapped_column(default=0)

    user_email: Mapped[str] = mapped_column(String(255), default="local-user", index=True)
