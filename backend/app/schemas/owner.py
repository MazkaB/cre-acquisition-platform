"""Owner Pydantic schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from app.schemas.common import ORMModel
from pydantic import BaseModel


class OwnerOut(ORMModel):
    id: uuid.UUID
    property_id: uuid.UUID
    owner_name: Optional[str] = None
    entity_name: Optional[str] = None
    registered_agent: Optional[str] = None
    mailing_address: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    source: str = "mock"
    simulated: bool = True
    confidence: float = 0.0
    linkedin: Optional[str] = None
    website: Optional[str] = None
    business_size: Optional[str] = None
    portfolio_notes: Optional[dict[str, Any]] = None
    dnc_listed: bool = False
    created_at: datetime


class OwnerEnrichment(BaseModel):
    linkedin: Optional[str] = None
    website: Optional[str] = None
    business_size: Optional[str] = None
    portfolio_notes: Optional[dict[str, Any]] = None
    previous_transactions: Optional[list[str]] = None
