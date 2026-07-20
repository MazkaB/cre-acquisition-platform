"""LangGraph StateGraph wiring of all 14 agents.

The graph orchestrates the full acquisition pipeline. Used by both the API
endpoint `/agents/run/pipeline` and the CLI `scripts/run_pipeline.py`.
"""
from __future__ import annotations

from typing import Any, Optional

from sqlalchemy.orm import Session

from app.agents.agent_base import agent_name_to_state_key
from app.agents.campaign import campaign_agent
from app.agents.ceo import ceo_agent
from app.agents.contact_enrichment import contact_enrichment_agent
from app.agents.crm import crm_agent
from app.agents.email_personalization import email_personalization_agent
from app.agents.gis import gis_agent
from app.agents.owner_intel import owner_intel_agent
from app.agents.reporting import reporting_agent
from app.agents.satellite import satellite_agent
from app.agents.scoring import scoring_agent
from app.agents.search import search_agent
from app.agents.state import AgentState
from app.agents.traffic import traffic_agent
from app.agents.voice import voice_agent
from app.agents.zoning import zoning_agent
from app.config import settings
from app.utils.logging import log

try:
    from langgraph.graph import END, START, StateGraph
    LANGGRAPH_AVAILABLE = True
except ImportError:  # pragma: no cover
    LANGGRAPH_AVAILABLE = False
    StateGraph = None  # type: ignore
    START = END = None  # type: ignore


# ---- Single-property analysis subgraph nodes ----

def _gis_node(state: AgentState, db: Session) -> AgentState:
    return gis_agent(dict(state), db)


def _satellite_node(state: AgentState, db: Session) -> AgentState:
    return satellite_agent(dict(state), db)


def _traffic_node(state: AgentState, db: Session) -> AgentState:
    return traffic_agent(dict(state), db)


def _zoning_node(state: AgentState, db: Session) -> AgentState:
    return zoning_agent(dict(state), db)


def _scoring_node(state: AgentState, db: Session) -> AgentState:
    return scoring_agent(dict(state), db)


def _owner_node(state: AgentState, db: Session) -> AgentState:
    return owner_intel_agent(dict(state), db)


def _enrichment_node(state: AgentState, db: Session) -> AgentState:
    return contact_enrichment_agent(dict(state), db)


def _email_node(state: AgentState, db: Session) -> AgentState:
    return email_personalization_agent(dict(state), db)


def _campaign_node(state: AgentState, db: Session) -> AgentState:
    return campaign_agent(dict(state), db)


def _voice_node(state: AgentState, db: Session) -> AgentState:
    return voice_agent(dict(state), db)


def _crm_node(state: AgentState, db: Session) -> AgentState:
    return crm_agent(dict(state), db)


def _reporting_node(state: AgentState, db: Session) -> AgentState:
    return reporting_agent(dict(state), db)


def _score_gate(state: AgentState) -> str:
    """Conditional edge: continue to outreach only if score >= threshold.

    BYOK: threshold read from settings table; falls back to settings.score_threshold.
    """
    scoring = state.get("scoring", {}) or {}
    score = scoring.get("acquisition_score")
    # Try BYOK threshold first
    threshold = settings.score_threshold
    try:
        from app.db.session import SessionLocal
        from app.services.settings_service import scoring_config

        db = SessionLocal()
        try:
            cfg = scoring_config(db)
            t = cfg.get("threshold")
            if isinstance(t, (int, float)):
                threshold = float(t)
        finally:
            db.close()
    except Exception:
        pass
    if score is None or score < threshold:
        return "skip_outreach"
    return "do_outreach"


def build_graph(db: Optional[Session] = None):
    """Build the LangGraph StateGraph.

    Each node calls its agent, which internally creates its own short-lived
    Session (thread-safe for parallel branches). The optional `db` arg here
    is kept for API symmetry but is NOT shared across nodes.
    """
    if not LANGGRAPH_AVAILABLE:
        raise RuntimeError("langgraph not installed")

    builder = StateGraph(AgentState)

    def _bind(fn):
        # Each agent creates and closes its own Session internally (see agent_base).
        return lambda state: fn(state, None)

    builder.add_node("gis_node", _bind(_gis_node))
    builder.add_node("satellite_node", _bind(_satellite_node))
    builder.add_node("traffic_node", _bind(_traffic_node))
    builder.add_node("zoning_node", _bind(_zoning_node))
    builder.add_node("scoring_node", _bind(_scoring_node))
    builder.add_node("owner_node", _bind(_owner_node))
    builder.add_node("enrichment_node", _bind(_enrichment_node))
    builder.add_node("email_node", _bind(_email_node))
    builder.add_node("campaign_node", _bind(_campaign_node))
    builder.add_node("voice_node", _bind(_voice_node))
    builder.add_node("crm_node", _bind(_crm_node))
    builder.add_node("reporting_node", _bind(_reporting_node))

    builder.add_edge(START, "gis_node")
    builder.add_edge(START, "satellite_node")
    builder.add_edge(START, "traffic_node")
    builder.add_edge(START, "zoning_node")

    builder.add_edge("gis_node", "scoring_node")
    builder.add_edge("satellite_node", "scoring_node")
    builder.add_edge("traffic_node", "scoring_node")
    builder.add_edge("zoning_node", "scoring_node")

    builder.add_conditional_edges(
        "scoring_node",
        _score_gate,
        {
            "do_outreach": "owner_node",
            "skip_outreach": "reporting_node",
        },
    )

    builder.add_edge("owner_node", "enrichment_node")
    builder.add_edge("enrichment_node", "email_node")
    builder.add_edge("email_node", "campaign_node")
    builder.add_edge("campaign_node", "voice_node")
    builder.add_edge("voice_node", "crm_node")
    builder.add_edge("crm_node", "reporting_node")
    builder.add_edge("reporting_node", END)

    return builder.compile()


def run_pipeline_for_property(property_id: str, db: Optional[Session] = None) -> dict[str, Any]:
    """Run the full pipeline for a single property (assumes property already exists)."""
    log.info("pipeline.run", property_id=property_id)
    state: AgentState = {
        "property_id": str(property_id),
        "errors": [],
        "trace": [],
    }
    graph = build_graph(db)
    final_state = graph.invoke(state)
    return dict(final_state)


def run_discovery_pipeline(bbox: list[float], db: Optional[Session] = None) -> dict[str, Any]:
    """Run only Search agent + Reporting (lightweight discovery)."""
    log.info("pipeline.discovery", bbox=bbox)
    state: AgentState = {
        "bbox": bbox,
        "errors": [],
        "trace": [],
    }
    # Agents return a slice dict; merge it into state for the next call.
    slice1 = search_agent(dict(state), db)
    state.update(slice1)
    slice2 = reporting_agent(dict(state), db)
    state.update(slice2)
    return dict(state)


def run_ceo_plan(db: Optional[Session] = None) -> dict[str, Any]:
    """Run CEO agent only."""
    state: AgentState = {"errors": [], "trace": []}
    slice_out = ceo_agent(dict(state), db)
    state.update(slice_out)
    return dict(state)
