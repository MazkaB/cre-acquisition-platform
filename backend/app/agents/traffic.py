"""Traffic Intelligence Agent — AADT estimation from road classification."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.property import Property

# Calibrated heuristic (NOT real AADT; based on FHWA class averages)
ROAD_AADT = {
    "motorway": (60_000, 100),
    "motorway_link": (15_000, 70),
    "trunk": (35_000, 85),
    "trunk_link": (12_000, 65),
    "primary": (22_000, 75),
    "primary_link": (10_000, 60),
    "secondary": (12_000, 55),
    "tertiary": (6_000, 40),
    "residential": (1_500, 25),
    "service": (500, 15),
}


def _traffic_prompt(state: dict, db: Session) -> str:
    prop = _load_property(state, db)
    if not prop:
        return ""
    return f"""You are a Traffic Intelligence Agent. Given OSM road class '{prop.road_class}',
calibrate an AADT (Annual Average Daily Traffic) estimate and traffic_score.

Respond with strict JSON:
{{
  "aadt_estimate": 5000,
  "peak_hour_factor": 0.10,
  "traffic_score": 0-100,
  "confidence": 0.0-1.0,
  "notes": "short text"
}}
"""


def _load_property(state: dict, db: Session):
    prop_id = state.get("property_id")
    if not prop_id:
        return None
    return db.get(Property, uuid.UUID(str(prop_id)))


@run_agent(
    "traffic",
    schema={
        "type": "object",
        "properties": {
            "aadt_estimate": {"type": "number"},
            "peak_hour_factor": {"type": "number"},
            "traffic_score": {"type": "number"},
            "confidence": {"type": "number"},
            "notes": {"type": "string"},
        },
        "required": ["traffic_score", "aadt_estimate"],
    },
)
def traffic_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    prop = _load_property(state, db)
    if not prop:
        raise ValueError("traffic_agent requires property_id")

    data = llm_parsed or {}
    aadt = data.get("aadt_estimate") or ROAD_AADT.get(prop.road_class or "residential", (2000, 30))[0]
    score = data.get("traffic_score") or ROAD_AADT.get(prop.road_class or "residential", (2000, 30))[1]

    data.setdefault("aadt_estimate", aadt)
    data.setdefault("traffic_score", score)
    data.setdefault("peak_hour_factor", 0.10)
    data.setdefault("confidence", 0.55)
    data.setdefault("notes", f"Estimated from OSM road_class={prop.road_class}")
    data["simulated"] = True
    return data


traffic_agent._prompt = _traffic_prompt  # type: ignore[attr-defined]
