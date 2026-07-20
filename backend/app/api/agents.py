"""Agents router — trigger / inspect agent runs."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.ceo import ceo_agent
from app.agents.graph import (
    build_graph,
    run_discovery_pipeline,
    run_pipeline_for_property,
)
from app.api.deps import AuthDep, DbDep
from app.db.models.agent_run import AgentRun
from app.db.models.property import Property
from app.services.osm import fetch_candidates_overpass

router = APIRouter(prefix="/agents", tags=["agents"], dependencies=[AuthDep])

# Map of manually-triggerable agents
_SINGLE_AGENTS = {
    "ceo": ceo_agent,
}


@router.get("/runs")
def list_runs(
    agent: str | None = None,
    status: str | None = None,
    limit: int = Query(100, le=500),
    db: Session = DbDep,
):
    stmt = select(AgentRun).order_by(AgentRun.started_at.desc()).limit(limit)
    if agent:
        stmt = stmt.where(AgentRun.agent_name == agent)
    if status:
        stmt = stmt.where(AgentRun.status == status)
    rows = db.execute(stmt).scalars().all()
    return [
        {
            "id": str(r.id),
            "agent_name": r.agent_name,
            "property_id": str(r.property_id) if r.property_id else None,
            "status": r.status,
            "latency_ms": r.latency_ms,
            "llm_tokens_in": r.llm_tokens_in,
            "llm_tokens_out": r.llm_tokens_out,
            "cost_usd": r.cost_usd,
            "error": r.error,
            "started_at": r.started_at.isoformat() if r.started_at else None,
            "ended_at": r.ended_at.isoformat() if r.ended_at else None,
        }
        for r in rows
    ]


@router.get("/runs/{run_id}")
def get_run(run_id: uuid.UUID, db: Session = DbDep):
    r = db.get(AgentRun, run_id)
    if not r:
        raise HTTPException(404, "Run not found")
    return {
        "id": str(r.id),
        "agent_name": r.agent_name,
        "property_id": str(r.property_id) if r.property_id else None,
        "input": r.input,
        "output": r.output,
        "status": r.status,
        "error": r.error,
        "llm_tokens_in": r.llm_tokens_in,
        "llm_tokens_out": r.llm_tokens_out,
        "cost_usd": r.cost_usd,
        "latency_ms": r.latency_ms,
        "started_at": r.started_at.isoformat() if r.started_at else None,
        "ended_at": r.ended_at.isoformat() if r.ended_at else None,
    }


@router.post("/run/discovery")
def run_discovery(
    request: Request,
    bbox: list[float] = Body(...),
    db: Session = DbDep,
):
    """Trigger the Search agent (Overpass) + Reporting for a bbox.

    Global rate-limit (1000/hour/IP) applies.
    """
    if len(bbox) != 4:
        raise HTTPException(400, "bbox must be [min_lng, min_lat, max_lng, max_lat]")
    result = run_discovery_pipeline(bbox, db)
    return {
        "candidates_count": len(result.get("candidates", [])),
        "report": result.get("report"),
        "trace": result.get("trace", []),
        "errors": result.get("errors", []),
    }


@router.post("/run/ceo")
def run_ceo(
    request: Request,
    db: Session = DbDep,
):
    slice_out = ceo_agent({"errors": [], "trace": []}, db)
    return {
        "objectives": slice_out.get("ceo_objectives"),
        "trace": slice_out.get("trace", []),
    }


@router.post("/run/pipeline/{property_id}")
def run_pipeline(
    request: Request,
    property_id: uuid.UUID,
    db: Session = DbDep,
):
    prop = db.get(Property, property_id)
    if not prop:
        raise HTTPException(404, "Property not found")
    result = run_pipeline_for_property(str(property_id), db)
    return {
        "property_id": str(property_id),
        "scoring": result.get("scoring"),
        "owner": result.get("owner"),
        "email_drafts": result.get("email_drafts"),
        "campaign_plan": result.get("campaign_plan"),
        "voice_script": result.get("voice_script"),
        "crm_updates": result.get("crm_updates"),
        "report": result.get("report"),
        "trace": result.get("trace", []),
        "errors": result.get("errors", []),
    }
