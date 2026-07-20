"""Contact Enrichment Agent — adds LinkedIn, website, business size, portfolio."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.owner import Owner


def _enrichment_prompt(state: dict, db: Session) -> str:
    owner = state.get("owner", {}) or {}
    return f"""You are a Contact Enrichment Agent. Build a SIMULATED enrichment profile
(no real LinkedIn/Apollo API connected in v1).

Owner:
- owner_name: {owner.get('owner_name')}
- entity_name: {owner.get('entity_name')}

Respond with strict JSON:
{{
  "linkedin": "https://www.linkedin.com/in/...",
  "website": "https://...",
  "business_size": "small|mid|large",
  "portfolio_notes": {{"notes": "...", "previous_holdings": 3}},
  "previous_transactions": ["..."]
}}
"""


@run_agent(
    "contact_enrichment",
    schema={
        "type": "object",
        "properties": {
            "linkedin": {"type": "string"},
            "website": {"type": "string"},
            "business_size": {"type": "string"},
            "portfolio_notes": {"type": "object"},
            "previous_transactions": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["business_size"],
    },
)
def contact_enrichment_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    owner_data = state.get("owner", {})
    owner_id = owner_data.get("id")
    if not owner_id:
        raise ValueError("contact_enrichment_agent requires state['owner']['id']")

    owner = db.get(Owner, uuid.UUID(str(owner_id)))
    if not owner:
        raise ValueError(f"Owner {owner_id} not found")

    data = llm_parsed if isinstance(llm_parsed, dict) else {}
    if not data.get("business_size"):
        data = {
            "linkedin": f"https://www.linkedin.com/in/{(owner.owner_name or 'unknown').lower().replace(' ', '-')}",
            "website": f"https://example-{(owner.entity_name or 'unknown').lower().replace(' ', '-')}.com",
            "business_size": "mid",
            "portfolio_notes": {"notes": "Simulated portfolio summary", "previous_holdings": 3},
            "previous_transactions": ["2021 - acquired retail pad", "2019 - developed QSR"],
        }

    # Persist on owner
    owner.linkedin = data.get("linkedin")
    owner.website = data.get("website")
    owner.business_size = data.get("business_size")
    owner.portfolio_notes = data.get("portfolio_notes")

    data["simulated"] = True
    return data


contact_enrichment_agent._prompt = _enrichment_prompt  # type: ignore[attr-defined]
