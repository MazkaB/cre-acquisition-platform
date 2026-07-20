"""Campaign Agent — runs multi-step email sequences (drafts only, HITL on each)."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.campaign import Campaign
from app.db.models.outreach import Outreach
from app.db.models.property import Property


def _campaign_prompt(state: dict, db: Session) -> str:
    return """You are a Campaign Agent. Given a property with a successful initial email,
plan a 3-step follow-up sequence.

Respond with strict JSON:
{
  "sequence": [
    {"day": 1, "template": "initial", "purpose": "introduction"},
    {"day": 5, "template": "followup_1", "purpose": "value props"},
    {"day": 12, "template": "case_study", "purpose": "proof"},
    {"day": 20, "template": "breakup", "purpose": "final"}
  ]
}
"""


@run_agent(
    "campaign",
    schema={
        "type": "object",
        "properties": {
            "sequence": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "day": {"type": "number"},
                        "template": {"type": "string"},
                        "purpose": {"type": "string"},
                    },
                },
            },
        },
        "required": ["sequence"],
    },
)
def campaign_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    prop_id_str = state.get("property_id")
    if not prop_id_str:
        raise ValueError("campaign_agent requires property_id")
    prop = db.get(Property, uuid.UUID(str(prop_id_str)))
    if not prop:
        raise ValueError(f"Property {prop_id_str} not found")
    owner_data = state.get("owner", {}) or {}

    data = llm_parsed if isinstance(llm_parsed, dict) and llm_parsed.get("sequence") else None
    if not data:
        data = {
            "sequence": [
                {"day": 1, "template": "initial", "purpose": "introduction"},
                {"day": 5, "template": "followup_1", "purpose": "value props"},
                {"day": 12, "template": "case_study", "purpose": "proof"},
                {"day": 20, "template": "breakup", "purpose": "final"},
            ]
        }

    # Ensure a Campaign exists (auto-create if missing)
    campaign = db.query(Campaign).filter(Campaign.name == "Default Acquisition Sequence").first()
    if not campaign:
        campaign = Campaign(
            name="Default Acquisition Sequence",
            description="Auto-created 4-step sequence",
            sequence=data["sequence"],
            status="active",
        )
        db.add(campaign)
        db.flush()

    # Pre-create follow-up drafts (pending_approval). The initial draft already exists
    # from email_personalization_agent; we add day 5/12/20 stubs.
    addr = f"{prop.address}, {prop.city}, {prop.state}" if prop.address else "your property"
    owner_id = owner_data.get("id")

    for i, step in enumerate(data["sequence"][1:], start=1):
        existing = (
            db.query(Outreach)
            .filter(
                Outreach.property_id == prop.id,
                Outreach.sequence_day == step["day"],
            )
            .first()
        )
        if existing:
            continue
        outreach = Outreach(
            property_id=prop.id,
            owner_id=uuid.UUID(str(owner_id)) if owner_id else None,
            campaign_id=campaign.id,
            channel="email",
            subject=f"Following up on {addr} (Day {step['day']})",
            body=(
                f"Hello {owner_data.get('owner_name', 'Owner')},\n\n"
                f"Wanted to follow up — purpose: {step.get('purpose', 'follow-up')}.\n\n"
                "Best regards,\nAcquisitions Team\n\n(Reply STOP to unsubscribe)"
            ),
            status="pending_approval",
            sequence_day=step["day"],
            sequence_index=i,
        )
        db.add(outreach)

    data["campaign_id"] = str(campaign.id)
    return data


campaign_agent._prompt = _campaign_prompt  # type: ignore[attr-defined]
