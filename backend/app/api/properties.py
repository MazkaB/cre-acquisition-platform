"""Properties router."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.agents.graph import run_pipeline_for_property
from app.db.models.property import Property
from app.db.models.scoring_run import PropertyScore
from app.schemas.property import (
    PropertyDetail,
    PropertyFilters,
    PropertyListResponse,
    PropertyOut,
    StatusUpdate,
)
from app.services.geo import get_lat_lng, latest_score
from app.api.deps import DbDep, AuthDep
from app.agents.llm import generate

router = APIRouter(prefix="/properties", tags=["properties"], dependencies=[AuthDep])


def _to_out(prop: Property, db: Session) -> PropertyOut:
    latlng = get_lat_lng(db, prop.id)
    score = latest_score(db, prop.id)
    return PropertyOut(
        id=prop.id,
        parcel_id=prop.parcel_id,
        source=prop.source,
        address=prop.address,
        city=prop.city,
        state=prop.state,
        county=prop.county,
        zip=prop.zip,
        lat=latlng[0] if latlng else 0.0,
        lng=latlng[1] if latlng else 0.0,
        acreage=prop.acreage,
        acreage_m2=prop.acreage_m2,
        zoning_code=prop.zoning_code,
        zoning_raw_text=prop.zoning_raw_text,
        road_class=prop.road_class,
        landuse=prop.landuse,
        is_corner=prop.is_corner,
        is_signalized=prop.is_signalized,
        status=prop.status,
        owner_id=prop.owner_id,
        acquisition_score=score.acquisition_score if score else None,
        confidence=score.confidence if score else None,
        created_at=prop.created_at,
        updated_at=prop.updated_at,
    )


@router.get("", response_model=PropertyListResponse)
def list_properties(
    state: str | None = None,
    county: str | None = None,
    city: str | None = None,
    zoning: str | None = None,
    min_score: float | None = None,
    max_score: float | None = None,
    min_acreage: float | None = None,
    status: str | None = None,
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = DbDep,
):
    stmt = select(Property)
    if state:
        stmt = stmt.where(Property.state == state.upper())
    if county:
        stmt = stmt.where(Property.county.ilike(f"%{county}%"))
    if city:
        stmt = stmt.where(Property.city.ilike(f"%{city}%"))
    if zoning:
        stmt = stmt.where(Property.zoning_code == zoning)
    if min_acreage:
        stmt = stmt.where(Property.acreage >= min_acreage)
    if status:
        stmt = stmt.where(Property.status == status)
    if q:
        stmt = stmt.where(
            or_(
                Property.parcel_id.ilike(f"%{q}%"),
                Property.address.ilike(f"%{q}%"),
            )
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.execute(count_stmt).scalar() or 0

    stmt = stmt.order_by(Property.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    props = db.execute(stmt).scalars().all()
    items = [_to_out(p, db) for p in props]

    # Apply score filters in Python (latest score) — simpler than lateral join for v1
    if min_score is not None or max_score is not None:
        filtered = []
        for it in items:
            s = it.acquisition_score
            if s is None:
                continue
            if min_score is not None and s < min_score:
                continue
            if max_score is not None and s > max_score:
                continue
            filtered.append(it)
        items = filtered
        total = len(items)

    return PropertyListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{property_id}", response_model=PropertyDetail)
def get_property(property_id: uuid.UUID, db: Session = DbDep):
    prop = db.get(Property, property_id)
    if not prop:
        raise HTTPException(404, "Property not found")
    base = _to_out(prop, db)
    score = latest_score(db, prop.id)

    owner_dict = None
    if prop.owner:
        owner_dict = {
            "id": str(prop.owner.id),
            "owner_name": prop.owner.owner_name,
            "entity_name": prop.owner.entity_name,
            "email": prop.owner.email,
            "phone": prop.owner.phone,
            "simulated": prop.owner.simulated,
            "confidence": prop.owner.confidence,
            "dnc_listed": prop.owner.dnc_listed,
        }

    latest_scores = None
    if score:
        latest_scores = {
            "acquisition_score": score.acquisition_score,
            "traffic_score": score.traffic_score,
            "visibility_score": score.visibility_score,
            "accessibility_score": score.accessibility_score,
            "corner_value_score": score.corner_value_score,
            "population_score": score.population_score,
            "income_score": score.income_score,
            "competition_score": score.competition_score,
            "development_score": score.development_score,
            "confidence": score.confidence,
            "rationale": score.rationale,
            "evidence": score.evidence,
        }

    return PropertyDetail(**base.model_dump(), owner=owner_dict, latest_scores=latest_scores)


@router.patch("/{property_id}/status", response_model=PropertyOut)
def update_status(property_id: uuid.UUID, body: StatusUpdate, db: Session = DbDep):
    prop = db.get(Property, property_id)
    if not prop:
        raise HTTPException(404, "Property not found")
    prop.status = body.status
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return _to_out(prop, db)


@router.post("/{property_id}/run-pipeline")
def run_pipeline(
    request: Request,
    property_id: uuid.UUID,
    db: Session = DbDep,
):
    """Run the full 14-agent pipeline for a single property.

    Global rate-limit (1000/hour/IP via Limiter.default_limits in main.py) applies.
    """
    prop = db.get(Property, property_id)
    if not prop:
        raise HTTPException(404, "Property not found")
    result = run_pipeline_for_property(str(property_id), db)
    # Strip non-serializable
    return {
        "property_id": str(property_id),
        "trace": result.get("trace", []),
        "errors": result.get("errors", []),
        "scoring": result.get("scoring"),
        "owner": result.get("owner"),
    }


@router.get("/{property_id}/insights")
def get_insights(
    request: Request,
    property_id: uuid.UUID,
    db: Session = DbDep,
):
    """Generate AI insights (cached via offline stub when no LLM)."""
    prop = db.get(Property, property_id)
    if not prop:
        raise HTTPException(404, "Property not found")
    score = latest_score(db, prop.id)
    prompt = (
        f"Property at {prop.address}, {prop.city}, {prop.state}. "
        f"Acreage: {prop.acreage}, zoning: {prop.zoning_code}, road: {prop.road_class}. "
        f"Acquisition score: {score.acquisition_score if score else 'unknown'}. "
        "Provide executive_summary, pros[], cons[], investment_thesis, "
        "redevelopment_potential, risk_assessment, comparables[] as strict JSON."
    )
    schema = {
        "type": "object",
        "properties": {
            "executive_summary": {"type": "string"},
            "pros": {"type": "array", "items": {"type": "string"}},
            "cons": {"type": "array", "items": {"type": "string"}},
            "investment_thesis": {"type": "string"},
            "redevelopment_potential": {"type": "string"},
            "risk_assessment": {"type": "string"},
            "comparables": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["executive_summary", "investment_thesis"],
    }
    resp = generate(prompt, response_schema=schema, temperature=0.4, max_output_tokens=1200)
    return resp.parsed or {"executive_summary": resp.text}
