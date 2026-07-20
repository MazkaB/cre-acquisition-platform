"""Common Pydantic types used across schemas."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class Evidence(BaseModel):
    """Evidence snippet attached to AI scores."""

    snippet: Optional[str] = None
    source: Optional[str] = None
    link: Optional[str] = None
    extra: Optional[dict[str, Any]] = None


class LatLng(BaseModel):
    lat: float
    lng: float


class BBox(BaseModel):
    """Bounding box: min_lng, min_lat, max_lng, max_lat."""

    min_lng: float
    min_lat: float
    max_lng: float
    max_lat: float

    def to_overpass(self) -> str:
        return f"{self.min_lat},{self.min_lng},{self.max_lat},{self.max_lng}"

    def to_str(self) -> str:
        return f"{self.min_lng},{self.min_lat},{self.max_lng},{self.max_lat}"


class AgentResponse(BaseModel):
    agent: str
    status: str = "success"
    output: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    latency_ms: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
