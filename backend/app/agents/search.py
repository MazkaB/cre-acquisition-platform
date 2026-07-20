"""Search Agent — discovers candidate properties via OSM Overpass.

This agent does NOT call the LLM for the discovery step itself (it's a pure
Overpass query + filtering step). It returns candidate property stubs which
later agents enrich.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.services.osm import fetch_candidates_overpass


@run_agent("search", use_llm=False)
def search_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    """Fetch candidates from OSM and persist them as Property rows."""
    bbox = state.get("bbox")
    if not bbox or len(bbox) != 4:
        raise ValueError("search_agent requires state['bbox'] = [min_lng, min_lat, max_lng, max_lat]")

    candidates = fetch_candidates_overpass(bbox, db)

    return {
        "count": len(candidates),
        "candidates": candidates[:200],  # cap trace size
        "bbox": bbox,
    }
