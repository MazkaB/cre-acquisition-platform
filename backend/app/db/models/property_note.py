"""Property notes (deal coordination) + favorites (watchlist)."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, JSONType, TimestampMixin, UUIDPK, UUIDType


class PropertyNote(Base, UUIDPK, TimestampMixin):
    """Free-form note/task attached to a property (deal coordination)."""

    __tablename__ = "property_notes"

    property_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType(), ForeignKey("properties.id"), index=True, nullable=False
    )

    # note | task
    kind: Mapped[str] = mapped_column(String(16), default="note", index=True)

    # For tasks: pending | done
    status: Mapped[str] = mapped_column(String(16), default="pending")

    body: Mapped[str] = mapped_column(Text, nullable=False)

    # Optional due date for tasks
    due_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    author: Mapped[Optional[str]] = mapped_column(String(255), default="local-user")


class PropertyFavorite(Base, UUIDPK, TimestampMixin):
    """Watchlist / favorite property flag (one row per user×property)."""

    __tablename__ = "property_favorites"

    property_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType(), ForeignKey("properties.id"), index=True, nullable=False
    )
    # In single-user v1, this is fixed to "local-user".
    user_email: Mapped[str] = mapped_column(String(255), default="local-user", index=True)
