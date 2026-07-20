"""Property-related Pydantic schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


# Lifecycle enum — enforced at API boundary
PropertyStatus = Literal[
    "discovered",
    "analyzing",
    "qualified",
    "contacted",
    "interested",
    "negotiating",
    "under_contract",
    "closed",
]


class PropertyBase(BaseModel):
    parcel_id: str
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    county: Optional[str] = None
    zip: Optional[str] = None
    acreage: Optional[float] = None
    zoning_code: Optional[str] = None
    road_class: Optional[str] = None
    landuse: Optional[str] = None
    status: str = "discovered"


class PropertyOut(PropertyBase, ORMModel):
    id: uuid.UUID
    lat: float
    lng: float
    acreage_m2: Optional[float] = None
    zoning_raw_text: Optional[str] = None
    is_corner: Optional[bool] = None
    is_signalized: Optional[bool] = None
    owner_id: Optional[uuid.UUID] = None
    acquisition_score: Optional[float] = None
    confidence: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class PropertyDetail(PropertyOut):
    owner: Optional[dict] = None
    latest_scores: Optional[dict] = None
    outreach_count: int = 0
    insights: Optional[dict] = None


class PropertyListResponse(BaseModel):
    items: list[PropertyOut]
    total: int
    page: int
    page_size: int


class PropertyFilters(BaseModel):
    state: Optional[str] = None
    county: Optional[str] = None
    city: Optional[str] = None
    zoning: Optional[str] = None
    min_score: Optional[float] = None
    max_score: Optional[float] = None
    min_acreage: Optional[float] = None
    status: Optional[str] = None
    q: Optional[str] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=500)


class StatusUpdate(BaseModel):
    status: PropertyStatus


class InsightsResponse(BaseModel):
    executive_summary: str
    pros: list[str]
    cons: list[str]
    investment_thesis: str
    redevelopment_potential: str
    risk_assessment: str
    comparables: list[str]
