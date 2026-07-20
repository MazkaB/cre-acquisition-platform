"""Zoning Intelligence Agent — extracts allowed uses, FAR, setbacks from zoning text."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.property import Property


def _zoning_prompt(state: dict, db: Session) -> str:
    prop = _load_property(state, db)
    if not prop:
        return ""
    return f"""You are a Zoning Intelligence Agent. Extract structured zoning data.

Property:
- zoning_code: {prop.zoning_code}
- zoning_raw_text: {prop.zoning_raw_text or '(unavailable — generate plausible defaults for retail/commercial)'}
- landuse: {prop.landuse}

Respond with strict JSON:
{{
  "allowed_uses": ["retail", "restaurant", "office"],
  "conditional_uses": ["drive-through", "fuel station"],
  "far_max": 0.5,
  "setback_front_ft": 25,
  "setback_side_ft": 10,
  "height_max_ft": 35,
  "overlay_districts": ["..."],
  "redevelopment_likelihood": "low|medium|high",
  "notes": "short text"
}}
"""


def _load_property(state: dict, db: Session):
    prop_id = state.get("property_id")
    if not prop_id:
        return None
    return db.get(Property, uuid.UUID(str(prop_id)))


@run_agent(
    "zoning",
    schema={
        "type": "object",
        "properties": {
            "allowed_uses": {"type": "array", "items": {"type": "string"}},
            "conditional_uses": {"type": "array", "items": {"type": "string"}},
            "far_max": {"type": "number"},
            "setback_front_ft": {"type": "number"},
            "setback_side_ft": {"type": "number"},
            "height_max_ft": {"type": "number"},
            "overlay_districts": {"type": "array", "items": {"type": "string"}},
            "redevelopment_likelihood": {"type": "string"},
            "notes": {"type": "string"},
        },
        "required": ["allowed_uses", "redevelopment_likelihood"],
    },
)
def zoning_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    prop = _load_property(state, db)
    if not prop:
        raise ValueError("zoning_agent requires property_id")

    data = llm_parsed or {}
    if not data.get("allowed_uses"):
        data = {
            "allowed_uses": ["retail", "office", "restaurant"],
            "conditional_uses": ["drive-through"],
            "far_max": 0.5,
            "setback_front_ft": 25,
            "setback_side_ft": 10,
            "height_max_ft": 35,
            "overlay_districts": [],
            "redevelopment_likelihood": "medium",
            "notes": "Default zoning estimate (no source text).",
        }

    # Persist some fields on the property
    if not prop.zoning_raw_text and data.get("notes"):
        prop.zoning_raw_text = data.get("notes")
    return data


zoning_agent._prompt = _zoning_prompt  # type: ignore[attr-defined]
