"""Outreach ORM model."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from app.db.base import UUIDType
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPK

if TYPE_CHECKING:
    from app.db.models.campaign import Campaign
    from app.db.models.owner import Owner
    from app.db.models.property import Property


class Outreach(Base, UUIDPK, TimestampMixin):
    __tablename__ = "outreach"

    property_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType(), ForeignKey("properties.id"), index=True
    )
    owner_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUIDType(), ForeignKey("owners.id"), nullable=True
    )
    campaign_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUIDType(), ForeignKey("campaigns.id"), nullable=True
    )

    channel: Mapped[str] = mapped_column(String(16), default="email")  # email|sms|direct_mail
    subject: Mapped[Optional[str]] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text)

    status: Mapped[str] = mapped_column(String(32), default="draft", index=True)
    # draft | pending_approval | approved | exported | rejected

    sequence_day: Mapped[int] = mapped_column(Integer, default=1)
    sequence_index: Mapped[int] = mapped_column(Integer, default=0)

    approved_by: Mapped[Optional[str]] = mapped_column(String(255))
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    export_batch_id: Mapped[Optional[str]] = mapped_column(String(64), index=True)

    property: "Mapped[Property]" = relationship("Property", back_populates="outreach")
    owner: "Mapped[Optional[Owner]]" = relationship("Owner")
    campaign: "Mapped[Optional[Campaign]]" = relationship("Campaign", back_populates="outreach")
