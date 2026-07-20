"""Voice Agent — generates a qualification call SCRIPT (no live call in v1).

Produces a transcript-style draft for human review. All calls `simulated=true`.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.call import Call
from app.db.models.property import Property


def _voice_prompt(state: dict, db: Session) -> str:
    prop_id = state.get("property_id")
    prop = db.get(Property, uuid.UUID(str(prop_id))) if prop_id else None
    owner = state.get("owner", {}) or {}
    if not prop:
        return ""
    return f"""You are a Voice Agent. Produce a SIMULATED qualification call transcript
(no live call is placed in v1).

Property: {prop.address}, {prop.city}, {prop.state}
Owner: {owner.get('owner_name')}

Respond with strict JSON:
{{
  "script": "Agent: Hello, this is X from Y... Owner: ...",
  "summary": "short summary",
  "disposition": "interested|not_interested|callback|dnc",
  "qualification_answers": {{"motivated_to_sell": "yes|no|unknown"}}
}}
"""


@run_agent(
    "voice",
    schema={
        "type": "object",
        "properties": {
            "script": {"type": "string"},
            "summary": {"type": "string"},
            "disposition": {"type": "string"},
            "qualification_answers": {"type": "object"},
        },
        "required": ["script", "disposition"],
    },
)
def voice_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    prop_id_str = state.get("property_id")
    if not prop_id_str:
        raise ValueError("voice_agent requires property_id")
    prop = db.get(Property, uuid.UUID(str(prop_id_str)))
    if not prop:
        raise ValueError(f"Property {prop_id_str} not found")

    owner_data = state.get("owner", {}) or {}

    # DNC check (compliance)
    if owner_data.get("dnc_listed"):
        data = {
            "script": "",
            "summary": "Skip: owner is on DNC list.",
            "disposition": "dnc",
            "qualification_answers": {},
            "skipped_reason": "dnc",
        }
    else:
        data = llm_parsed if isinstance(llm_parsed, dict) and llm_parsed.get("script") else None
        if data is None:
            data = {
                "script": (
                    f"Agent: Hello, may I speak with {owner_data.get('owner_name', 'the owner')}? "
                    "I'm calling about your property at "
                    f"{prop.address}, {prop.city}, {prop.state}. "
                    "Are you open to discussing a possible acquisition?\n\n"
                    "Owner: (simulated) Could be — what's your offer range?\n\n"
                    "Agent: ..."
                ),
                "summary": "Simulated qualification call.",
                "disposition": "callback",
                "qualification_answers": {
                    "motivated_to_sell": "unknown",
                    "asking_price": "unknown",
                },
            }

    # Persist Call row
    call = Call(
        property_id=prop.id,
        owner_id=uuid.UUID(str(owner_data["id"])) if owner_data.get("id") else None,
        transcript=data.get("script"),
        summary=data.get("summary"),
        disposition=data.get("disposition"),
        details=data.get("qualification_answers"),
        simulated=True,
    )
    db.add(call)
    db.flush()

    data["call_id"] = str(call.id)
    data["simulated"] = True
    return data


voice_agent._prompt = _voice_prompt  # type: ignore[attr-defined]
