"""Satellite Vision Agent — analyzes OSM static map tile via Gemini Vision."""
from __future__ import annotations

import io
import uuid
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.property import Property


def _satellite_prompt(state: dict, db: Session) -> str:
    prop = _load_property(state, db)
    if not prop:
        return ""
    return f"""You are a Satellite Vision Agent analyzing an aerial-style map tile centered on a property.

Property context:
- address: {prop.address}
- landuse: {prop.landuse}
- road_class: {prop.road_class}

Estimate:
- Building condition / vacancy indicators (assume retail CRE context)
- Adjacent retailer presence
- Land utilization (0-100, lower = more redevelopment potential)

Respond with strict JSON:
{{
  "development_score": 0-100,
  "land_utilization": 0-100,
  "vacancy_signal": "low|medium|high",
  "evidence": ["observation 1", "observation 2"]
}}
"""


def _satellite_image(state: dict, db: Session):
    """Fetch an OSM static tile for the property location (PNG bytes)."""
    prop = _load_property(state, db)
    if not prop:
        return None
    from app.services.geo import get_lat_lng

    latlng = get_lat_lng(db, prop.id)
    if not latlng:
        return None
    lat, lng = latlng
    zoom = 18
    # Single-tile fetch (small bbox)
    url = (
        f"https://staticmap.openstreetmap.de/staticmap.php?center={lat},{lng}"
        f"&zoom={zoom}&size=600x600&maptype=mapnik"
    )
    try:
        resp = httpx.get(url, timeout=15.0)
        if resp.status_code == 200 and resp.content:
            return [resp.content]
    except Exception:
        return None
    return None


def _load_property(state: dict, db: Session):
    prop_id = state.get("property_id")
    if not prop_id:
        return None
    return db.get(Property, uuid.UUID(str(prop_id)))


@run_agent(
    "satellite",
    schema={
        "type": "object",
        "properties": {
            "development_score": {"type": "number"},
            "land_utilization": {"type": "number"},
            "vacancy_signal": {"type": "string"},
            "evidence": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["development_score"],
    },
)
def satellite_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    prop = _load_property(state, db)
    if not prop:
        raise ValueError("satellite_agent requires property_id")

    data = llm_parsed or {}
    if not data.get("development_score"):
        # Heuristic fallback when no image
        util = 70
        if prop.landuse in ("retail", "commercial"):
            util = 60
        elif prop.landuse in ("vacant", "construction", "brownfield"):
            util = 10
        dev_score = max(10, 100 - util)
        data = {
            "development_score": dev_score,
            "land_utilization": util,
            "vacancy_signal": "medium",
            "evidence": [f"landuse={prop.landuse}", "static tile not available"],
        }
    return data


satellite_agent._prompt = _satellite_prompt  # type: ignore[attr-defined]
satellite_agent._images = _satellite_image  # type: ignore[attr-defined]
