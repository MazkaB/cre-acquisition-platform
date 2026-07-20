"""Reporting Agent — produces daily KPI report JSON."""
from __future__ import annotations

import time
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.agent_run import AgentRun
from app.db.models.outreach import Outreach
from app.db.models.property import Property
from app.db.models.scoring_run import PropertyScore

# In-process cache to avoid LLM call on every /reports/daily poll.
# TTL = 5 minutes. Cache key is property_id (None for global report).
_REPORT_CACHE: dict = {}  # {key: (expires_at, output)}
_REPORT_TTL_SECONDS = 300


def _report_prompt(state: dict, db: Session) -> str:
    # Cache: skip LLM call if we have a recent report (within TTL).
    # The agent's inner fn will fall back to a templated narrative using
    # current KPIs without burning LLM tokens.
    key = "__global_report__"
    cached = _REPORT_CACHE.get(key)
    if cached and cached[0] > time.time():
        return ""  # signal agent_base to skip LLM
    return """You are a Reporting Agent. Produce an executive 3-line narrative summary
in JSON: {"narrative": "...", "top_opportunity": "..."}"""


@run_agent(
    "reporting",
    schema={
        "type": "object",
        "properties": {
            "narrative": {"type": "string"},
            "top_opportunity": {"type": "string"},
        },
        "required": ["narrative"],
    },
)
def reporting_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    since = datetime.utcnow() - timedelta(days=1)
    total_props = db.scalar(select(func.count(Property.id))) or 0
    scored = db.scalar(select(func.count(PropertyScore.id))) or 0
    emails = db.scalar(select(func.count(Outreach.id)).where(Outreach.channel == "email")) or 0
    pending_approval = db.scalar(
        select(func.count(Outreach.id)).where(Outreach.status == "pending_approval")
    ) or 0
    runs = db.scalar(select(func.count(AgentRun.id)).where(AgentRun.started_at >= since)) or 0

    top = db.execute(
        select(Property, PropertyScore.acquisition_score)
        .join(PropertyScore, PropertyScore.property_id == Property.id)
        .order_by(PropertyScore.acquisition_score.desc())
        .limit(1)
    ).first()

    top_str = ""
    if top:
        prop, score = top
        top_str = f"{prop.address or prop.parcel_id} ({score:.1f})"

    data = llm_parsed if isinstance(llm_parsed, dict) else {}
    # If we hit the cache (LLM skipped), return cached narrative + fresh KPIs
    cached = _REPORT_CACHE.get("__global_report__")
    if cached and not data:
        cached_narrative = cached[1].get("narrative", "")
    else:
        cached_narrative = ""

    narrative = data.get("narrative") or cached_narrative or (
        f"Pipeline: {total_props} properties, {scored} scored, {emails} emails drafted "
        f"({pending_approval} pending approval). {runs} agent runs in the last 24h."
    )

    output = {
        "narrative": narrative,
        "top_opportunity": data.get("top_opportunity") or (cached[1].get("top_opportunity") if cached else None) or top_str,
        "kpis": {
            "total_properties": total_props,
            "total_scored": scored,
            "total_emails": emails,
            "pending_approval": pending_approval,
            "agent_runs_24h": runs,
        },
        "generated_at": datetime.utcnow().isoformat(),
    }

    # Update cache when we made an LLM call
    if data:
        _REPORT_CACHE["__global_report__"] = (
            time.time() + _REPORT_TTL_SECONDS,
            {"narrative": narrative, "top_opportunity": output["top_opportunity"]},
        )

    return output


reporting_agent._prompt = _report_prompt  # type: ignore[attr-defined]
