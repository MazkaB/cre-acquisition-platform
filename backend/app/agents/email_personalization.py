"""Email Personalization Agent — generates personalized outreach drafts."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.outreach import Outreach
from app.db.models.property import Property


def _email_prompt(state: dict, db: Session) -> str:
    prop_id = state.get("property_id")
    prop = db.get(Property, uuid.UUID(str(prop_id))) if prop_id else None
    owner = state.get("owner", {}) or {}
    scoring = state.get("scoring", {}) or {}
    if not prop:
        return ""
    return f"""You are an Email Personalization Agent. Write ONE concise, personalized cold
acquisition email. Keep under 130 words. No false specifics.

Property:
- address: {prop.address}, {prop.city}, {prop.state}
- road_class: {prop.road_class}
- acreage: {prop.acreage}
- acquisition_score: {scoring.get('acquisition_score')}

Owner: {owner.get('owner_name')} ({owner.get('entity_name')})

Respond with strict JSON:
{{
  "subject": "...",
  "body": "Hello ...\\n\\n...\\n\\nBest regards,\\nAcquisitions Team\\n\\n(Reply STOP to unsubscribe)"
}}
"""


@run_agent(
    "email_personalization",
    schema={
        "type": "object",
        "properties": {
            "subject": {"type": "string"},
            "body": {"type": "string"},
        },
        "required": ["subject", "body"],
    },
)
def email_personalization_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    prop_id_str = state.get("property_id")
    if not prop_id_str:
        raise ValueError("email_personalization_agent requires property_id")
    prop = db.get(Property, uuid.UUID(str(prop_id_str)))
    if not prop:
        raise ValueError(f"Property {prop_id_str} not found")
    owner_data = state.get("owner", {}) or {}
    owner_id = owner_data.get("id")

    data = llm_parsed if isinstance(llm_parsed, dict) and llm_parsed.get("body") else None
    if data is None:
        addr = f"{prop.address}, {prop.city}, {prop.state}" if prop.address else "your property"
        data = {
            "subject": f"Interest in your property at {addr}",
            "body": (
                f"Hello {owner_data.get('owner_name', 'Owner')},\n\n"
                f"I came across {addr} and was impressed by its visibility from a major road. "
                "We're actively acquiring sites in this corridor and would value a brief conversation.\n\n"
                "Best regards,\nAcquisitions Team\n\n(Reply STOP to unsubscribe)"
            ),
        }

    # Persist as a draft Outreach row
    outreach = Outreach(
        property_id=prop.id,
        owner_id=uuid.UUID(str(owner_id)) if owner_id else None,
        channel="email",
        subject=data.get("subject"),
        body=data.get("body"),
        status="pending_approval",
        sequence_day=1,
        sequence_index=0,
    )
    db.add(outreach)
    db.flush()
    data["id"] = str(outreach.id)
    data["status"] = "pending_approval"
    return data


email_personalization_agent._prompt = _email_prompt  # type: ignore[attr-defined]
