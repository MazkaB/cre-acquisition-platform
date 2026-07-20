"""Call (voice) ORM model — used for simulated transcripts in v1."""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import Boolean, ForeignKey, String, Text
from app.db.base import UUIDType
from app.db.base import JSONType
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPK

if TYPE_CHECKING:
    from app.db.models.owner import Owner
    from app.db.models.property import Property


class Call(Base, UUIDPK, TimestampMixin):
    __tablename__ = "calls"

    property_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType(), ForeignKey("properties.id"), index=True
    )
    owner_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUIDType(), ForeignKey("owners.id"), nullable=True
    )

    transcript: Mapped[Optional[str]] = mapped_column(Text)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    disposition: Mapped[Optional[str]] = mapped_column(String(64))
    details: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    simulated: Mapped[bool] = mapped_column(Boolean, default=True)

    property: "Property" = relationship("Property")  # type: ignore[assignment]
    owner: "Optional[Owner]" = relationship("Owner")  # type: ignore[assignment]
