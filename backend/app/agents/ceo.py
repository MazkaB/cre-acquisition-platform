"""CEO Agent — global planning, task delegation, daily objectives."""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.property import Property
from app.db.models.scoring_run import PropertyScore

_DEFAULT_PLAYBOOK = {
    "target_states": ["AZ"],
    "target_counties": ["Maricopa County"],
    "property_types": ["retail", "vacant_land"],
    "min_acreage": 0.5,
    "min_score": 60,
    "outreach_per_week": 50,
}


def _ceo_prompt(state: dict, db: Session) -> str:
    playbook = state.get("playbook") or _DEFAULT_PLAYBOOK
    return f"""You are the CEO Agent of a commercial real estate acquisition platform.

Generate 3-5 concrete daily objectives plus a prioritized task list for the
Search, Analysis, Owner, and Outreach teams based on this playbook.

Playbook:
{playbook}

Respond with strict JSON:
{{
  "daily_objectives": ["...", "..."],
  "task_assignments": [
    {{"team": "search", "task": "...", "priority": "high|medium|low"}},
    {{"team": "analysis", "task": "...", "priority": "..."}},
    {{"team": "owner", "task": "...", "priority": "..."}},
    {{"team": "outreach", "task": "...", "priority": "..."}}
  ],
  "kpi_targets": {{
    "properties_to_discover": 100,
    "properties_to_score": 50,
    "owners_to_enrich": 30,
    "emails_to_draft": 20
  }}
}}
"""


@run_agent(
    "ceo",
    schema={
        "type": "object",
        "properties": {
            "daily_objectives": {"type": "array", "items": {"type": "string"}},
            "task_assignments": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "team": {"type": "string"},
                        "task": {"type": "string"},
                        "priority": {"type": "string"},
                    },
                },
            },
            "kpi_targets": {"type": "object"},
        },
        "required": ["daily_objectives", "task_assignments", "kpi_targets"],
    },
    temperature=0.4,
)
def ceo_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    """Plan and produce KPI snapshot."""
    # KPI snapshot from DB
    total_props = db.scalar(select(Property.id))
    props_count = db.execute(
        select(Property.__table__.c.id)
    ).all()
    scored = db.execute(
        select(PropertyScore.__table__.c.id)
    ).all()

    data = llm_parsed or {}
    return {
        "daily_objectives": data.get("daily_objectives", [
            "Discover 100 new properties",
            "Score 50 high-priority parcels",
            "Enrich owners for qualified properties",
            "Draft 20 personalized emails",
        ]),
        "task_assignments": data.get("task_assignments", []),
        "kpi_targets": data.get("kpi_targets", {}),
        "kpi_snapshot": {
            "total_properties": len(props_count),
            "total_scored": len(scored),
        },
    }


# Attach prompt builder
ceo_agent._prompt = _ceo_prompt  # type: ignore[attr-defined]
