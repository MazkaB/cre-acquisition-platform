"""Shared LangGraph agent state.

The AgentState is a TypedDict carried through the StateGraph. Each agent reads
relevant slices and writes back its output slice. Every agent also writes an
`agent_runs` row via the helper in `agent_base.py`.

IMPORTANT for LangGraph parallel branches: keys with `add_messages`-style
reducers (here: `trace`, `errors`) can be safely written concurrently by
multiple parallel nodes. All other keys should only be written by ONE node
per step. To enforce this, agents RETURN only their own slice + reducer
contributions (see agent_base.py), never the full state.
"""
from __future__ import annotations

from operator import add
from typing import Annotated, Any, Optional, TypedDict


class AgentState(TypedDict, total=False):
    # Input context (set once at graph start, never modified by nodes)
    property_id: Optional[str]
    bbox: Optional[list[float]]       # [min_lng, min_lat, max_lng, max_lat]
    area_name: Optional[str]
    playbook: Optional[dict[str, Any]]

    # Search output
    candidates: list[dict[str, Any]]

    # Analysis outputs (per current property) — each written by ONE node
    gis: dict[str, Any]
    satellite: dict[str, Any]
    traffic: dict[str, Any]
    zoning: dict[str, Any]
    scoring: dict[str, Any]

    # Owner & outreach
    owner: dict[str, Any]
    enrichment: dict[str, Any]
    email_drafts: list[dict[str, Any]]
    campaign_plan: dict[str, Any]
    voice_script: dict[str, Any]

    # CRM
    crm_updates: list[dict[str, Any]]

    # Reporting
    report: dict[str, Any]

    # CEO
    ceo_objectives: list[str]

    # Telemetry / errors — append-only across all parallel nodes
    errors: Annotated[list[str], add]
    trace: Annotated[list[dict[str, Any]], add]
