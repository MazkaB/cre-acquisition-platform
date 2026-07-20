"""Owner ORM model."""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import Boolean, Float, ForeignKey, String, Text
from app.db.base import UUIDType
from app.db.base import JSONType
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPK

if TYPE_CHECKING:
    from app.db.models.property import Property


class Owner(Base, UUIDPK, TimestampMixin):
    __tablename__ = "owners"

    property_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType(), ForeignKey("properties.id"), index=True
    )

    owner_name: Mapped[Optional[str]] = mapped_column(String(255))
    entity_name: Mapped[Optional[str]] = mapped_column(String(255))
    registered_agent: Mapped[Optional[str]] = mapped_column(String(255))

    mailing_address: Mapped[Optional[str]] = mapped_column(Text)
    email: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(64))

    source: Mapped[str] = mapped_column(String(16), default="mock")
    simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)

    # Enrichment fields
    linkedin: Mapped[Optional[str]] = mapped_column(Text)
    website: Mapped[Optional[str]] = mapped_column(Text)
    business_size: Mapped[Optional[str]] = mapped_column(String(64))
    portfolio_notes: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)

    # Compliance
    dnc_listed: Mapped[bool] = mapped_column(Boolean, default=False)

    property: "Mapped[Property]" = relationship(
        "Property", foreign_keys=[property_id], back_populates="owner"
    )
