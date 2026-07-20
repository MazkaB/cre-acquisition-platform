"""Owner Intelligence Agent — finds owners / LLCs via deterministic mock generator.

In v1, no real skip-trace APIs. Uses rule-based generator + LLM narrative.
Output clearly flagged `simulated=true`.
"""
from __future__ import annotations

import random
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.owner import Owner
from app.db.models.property import Property
from app.services.owner_mock import generate_mock_owner


def _owner_prompt(state: dict, db: Session) -> str:
    prop = db.get(Property, uuid.UUID(str(state["property_id"]))) if state.get("property_id") else None
    if not prop:
        return ""
    return f"""You are an Owner Intelligence Agent. Generate plausible owner record data
(this is a v1 SIMULATION — no real skip-trace API is connected).

Property:
- address: {prop.address}
- city, state: {prop.city}, {prop.state}

Produce realistic but synthetic owner info. Respond with strict JSON:
{{
  "owner_name": "John Smith",
  "entity_name": "Smith Holdings LLC",
  "registered_agent": "Jane Smith",
  "mailing_address": "...",
  "email": "...",
  "phone": "(555) 555-5555",
  "confidence": 0.0-1.0
}}
"""


@run_agent(
    "owner_intel",
    schema={
        "type": "object",
        "properties": {
            "owner_name": {"type": "string"},
            "entity_name": {"type": "string"},
            "registered_agent": {"type": "string"},
            "mailing_address": {"type": "string"},
            "email": {"type": "string"},
            "phone": {"type": "string"},
            "confidence": {"type": "number"},
        },
        "required": ["owner_name", "confidence"],
    },
)
def owner_intel_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    prop_id_str = state.get("property_id")
    if not prop_id_str:
        raise ValueError("owner_intel_agent requires property_id")
    prop = db.get(Property, uuid.UUID(str(prop_id_str)))
    if not prop:
        raise ValueError(f"Property {prop_id_str} not found")

    # Use LLM result if valid; else generate mock
    data = llm_parsed if isinstance(llm_parsed, dict) and llm_parsed.get("owner_name") else None
    if data is None:
        data = generate_mock_owner(prop)

    # Persist
    owner = Owner(
        property_id=prop.id,
        owner_name=data.get("owner_name"),
        entity_name=data.get("entity_name"),
        registered_agent=data.get("registered_agent"),
        mailing_address=data.get("mailing_address"),
        email=data.get("email"),
        phone=data.get("phone"),
        source="mock",
        simulated=True,
        confidence=float(data.get("confidence", 0.6)),
        dnc_listed=random.random() < 0.30,
    )
    db.add(owner)
    db.flush()
    prop.owner_id = owner.id

    data["id"] = str(owner.id)
    data["simulated"] = True
    data["dnc_listed"] = owner.dnc_listed
    return data


owner_intel_agent._prompt = _owner_prompt  # type: ignore[attr-defined]
