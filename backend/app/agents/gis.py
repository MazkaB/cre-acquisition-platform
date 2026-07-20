"""GIS Intelligence Agent — accessibility, corner lot, driveways, parcel geometry."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.property import Property


def _gis_prompt(state: dict, db: Session) -> str:
    prop = _load_property(state, db)
    if not prop:
        return ""
    return f"""You are a GIS Intelligence Agent. Analyze parcel geometry and accessibility.

Property:
- address: {prop.address}
- acreage: {prop.acreage}
- road_class: {prop.road_class}
- landuse: {prop.landuse}
- is_corner (preliminary): {prop.is_corner}
- is_signalized: {prop.is_signalized}

Score accessibility 0-100 considering:
- Corner visibility (hard corners score higher)
- Number of access points / driveways
- Proximity to signalized intersection
- Median cuts

Respond with strict JSON:
{{
  "accessibility_score": 0-100,
  "corner_value_score": 0-100,
  "evidence": ["reason 1", "reason 2"],
  "notes": "short text"
}}
"""


def _load_property(state: dict, db: Session):
    prop_id = state.get("property_id")
    if not prop_id:
        return None
    return db.get(Property, uuid.UUID(str(prop_id)))


@run_agent(
    "gis",
    schema={
        "type": "object",
        "properties": {
            "accessibility_score": {"type": "number"},
            "corner_value_score": {"type": "number"},
            "evidence": {"type": "array", "items": {"type": "string"}},
            "notes": {"type": "string"},
        },
        "required": ["accessibility_score", "corner_value_score"],
    },
)
def gis_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    """Compute GIS-based accessibility + corner scores."""
    prop = _load_property(state, db)
    if not prop:
        raise ValueError("gis_agent requires valid property_id in state")

    data = llm_parsed or {}

    # If LLM didn't return sensible values, derive from property attributes
    if not data.get("accessibility_score"):
        access = 50
        if prop.is_corner:
            access += 20
        if prop.is_signalized:
            access += 15
        if prop.road_class in ("primary", "trunk", "motorway"):
            access += 10
        access = min(100, access)
        corner = 80 if prop.is_corner else 40
        data = {
            "accessibility_score": access,
            "corner_value_score": corner,
            "evidence": [f"is_corner={prop.is_corner}", f"road_class={prop.road_class}"],
            "notes": "Derived from OSM tags",
        }

    # Persist flags on property
    prop.is_corner = prop.is_corner if prop.is_corner is not None else (data["corner_value_score"] >= 70)

    return data


gis_agent._prompt = _gis_prompt  # type: ignore[attr-defined]
