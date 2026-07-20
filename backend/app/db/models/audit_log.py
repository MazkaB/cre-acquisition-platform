"""AuditLog ORM model."""
from __future__ import annotations

import uuid
from typing import Any, Optional

from sqlalchemy import String, Text
from app.db.base import UUIDType
from app.db.base import JSONType
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPK


class AuditLog(Base, UUIDPK, TimestampMixin):
    __tablename__ = "audit_logs"

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUIDType(), nullable=True)
    user_email: Mapped[Optional[str]] = mapped_column(String(255))
    action: Mapped[str] = mapped_column(String(64), index=True)
    target_type: Mapped[Optional[str]] = mapped_column(String(64))
    target_id: Mapped[Optional[str]] = mapped_column(String(128))
    payload: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    note: Mapped[Optional[str]] = mapped_column(Text)
