"""CRM Agent — manages property lifecycle transitions and activity timeline."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.audit_log import AuditLog
from app.db.models.property import Property


_LIFECYCLE = [
    "discovered",
    "analyzing",
    "qualified",
    "contacted",
    "interested",
    "negotiating",
    "under_contract",
    "closed",
]


def _crm_prompt(state: dict, db: Session) -> str:
    return """You are a CRM Agent. Summarize today's pipeline activity in 2-3 sentences.
Respond with strict JSON: {"summary": "...", "next_action": "..."}"""


@run_agent(
    "crm",
    schema={
        "type": "object",
        "properties": {
            "summary": {"type": "string"},
            "next_action": {"type": "string"},
        },
        "required": ["summary"],
    },
)
def crm_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    prop_id_str = state.get("property_id")
    prop = None
    if prop_id_str:
        prop = db.get(Property, uuid.UUID(str(prop_id_str)))

    transitions = []
    summary = ""
    next_action = ""

    if prop:
        # Advance lifecycle if scoring produced a qualifying score
        scoring = state.get("scoring", {}) or {}
        score = scoring.get("acquisition_score")
        if score is not None:
            current_idx = _LIFECYCLE.index(prop.status) if prop.status in _LIFECYCLE else 0
            if score >= 60 and current_idx < _LIFECYCLE.index("qualified"):
                prop.status = "qualified"
                transitions.append(f"discovered->qualified (score={score})")
            elif score is not None and current_idx == 0:
                prop.status = "analyzing"
                transitions.append("discovered->analyzing")

        # After outreach drafted → contacted
        if state.get("email_drafts") or state.get("owner"):
            if prop.status == "qualified":
                prop.status = "contacted"
                transitions.append("qualified->contacted")

        data = llm_parsed if isinstance(llm_parsed, dict) else {}
        summary = data.get("summary") or (
            f"Property {prop.parcel_id} advanced to '{prop.status}'. "
            + ("; ".join(transitions) if transitions else "No lifecycle changes.")
        )
        next_action = data.get("next_action") or f"Review property {prop.parcel_id} for next step."

        db.add(AuditLog(
            action="crm_transition",
            target_type="property",
            target_id=str(prop.id),
            payload={"status": prop.status, "transitions": transitions, "score": score},
        ))
    else:
        summary = "CRM snapshot: no property context."
        next_action = "Awaiting tasks."

    return {
        "summary": summary,
        "next_action": next_action,
        "transitions": transitions,
    }


crm_agent._prompt = _crm_prompt  # type: ignore[attr-defined]
