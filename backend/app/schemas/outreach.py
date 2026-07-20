"""Outreach & Campaign Pydantic schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel

from app.schemas.common import ORMModel


OutreachStatus = Literal[
    "draft",
    "pending_approval",
    "approved",
    "exported",
    "rejected",
]
OutreachChannel = Literal["email", "sms", "direct_mail"]


class OutreachOut(ORMModel):
    id: uuid.UUID
    property_id: uuid.UUID
    owner_id: Optional[uuid.UUID] = None
    campaign_id: Optional[uuid.UUID] = None
    channel: str
    subject: Optional[str] = None
    body: str
    status: str
    sequence_day: int
    sequence_index: int
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    export_batch_id: Optional[str] = None
    created_at: datetime
    # joined
    property_address: Optional[str] = None
    owner_name: Optional[str] = None


class OutreachCreate(BaseModel):
    property_id: uuid.UUID
    channel: str = "email"
    sequence_day: int = 1
    sequence_index: int = 0
    campaign_id: Optional[uuid.UUID] = None


class OutreachUpdate(BaseModel):
    subject: Optional[str] = None
    body: Optional[str] = None
    status: Optional[OutreachStatus] = None


class CampaignSequenceStep(BaseModel):
    day: int
    channel: str = "email"
    template: str = "initial"


class CampaignOut(ORMModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    target_filter: Optional[dict[str, Any]] = None
    status: str
    sequence: list[dict[str, Any]]
    created_at: datetime


class CampaignCreate(BaseModel):
    name: str
    description: Optional[str] = None
    target_filter: Optional[dict[str, Any]] = None
    sequence: list[dict[str, Any]] = []


class ExportRequest(BaseModel):
    channel: str = "email"  # email | sms | direct_mail
    outreach_ids: Optional[list[uuid.UUID]] = None  # if None, export all approved
