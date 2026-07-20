"""Campaign ORM model."""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import String, Text
from app.db.base import UUIDType
from app.db.base import JSONType
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPK

if TYPE_CHECKING:
    from app.db.models.outreach import Outreach


class Campaign(Base, UUIDPK, TimestampMixin):
    __tablename__ = "campaigns"

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)
    target_filter: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active")

    # [{day:1, channel:'email', template:'initial'}, {day:5,...}]
    sequence: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, default=list)

    outreach: "Mapped[list[Outreach]]" = relationship("Outreach", back_populates="campaign")
