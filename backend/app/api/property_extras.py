"""Property extras router — notes, favorites, comparison, saved searches."""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import AuthDep, DbDep
from app.db.models.property import Property
from app.db.models.property_note import PropertyFavorite, PropertyNote
from app.db.models.saved_search import SavedSearch
from app.schemas.settings import (
    PropertyFavoriteOut,
    PropertyNoteCreate,
    PropertyNoteOut,
    PropertyNoteUpdate,
    SavedSearchCreate,
    SavedSearchOut,
    SavedSearchUpdate,
)
from app.services.geo import latest_score

# ---------- Notes ----------

notes_router = APIRouter(
    prefix="/properties/{property_id}/notes",
    tags=["property-notes"],
    dependencies=[AuthDep],
)


@notes_router.get("", response_model=list[PropertyNoteOut])
def list_notes(property_id: uuid.UUID, db: Session = DbDep):
    return list(
        db.execute(
            select(PropertyNote)
            .where(PropertyNote.property_id == property_id)
            .order_by(PropertyNote.created_at.desc())
        ).scalars().all()
    )


@notes_router.post("", response_model=PropertyNoteOut)
def create_note(property_id: uuid.UUID, body: PropertyNoteCreate, db: Session = DbDep):
    if not db.get(Property, property_id):
        raise HTTPException(404, "Property not found")
    n = PropertyNote(
        property_id=property_id,
        kind=body.kind,
        body=body.body,
        status=body.status,
        due_at=body.due_at,
    )
    db.add(n)
    db.commit()
    db.refresh(n)
    return n


@notes_router.patch("/{note_id}", response_model=PropertyNoteOut)
def update_note(
    property_id: uuid.UUID,
    note_id: uuid.UUID,
    body: PropertyNoteUpdate,
    db: Session = DbDep,
):
    n = db.get(PropertyNote, note_id)
    if not n or n.property_id != property_id:
        raise HTTPException(404, "Note not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(n, k, v)
    db.add(n)
    db.commit()
    db.refresh(n)
    return n


@notes_router.delete("/{note_id}")
def delete_note(property_id: uuid.UUID, note_id: uuid.UUID, db: Session = DbDep):
    n = db.get(PropertyNote, note_id)
    if not n or n.property_id != property_id:
        raise HTTPException(404, "Note not found")
    db.delete(n)
    db.commit()
    return {"deleted": str(note_id)}


# ---------- Favorites ----------

favorites_router = APIRouter(
    prefix="/favorites",
    tags=["favorites"],
    dependencies=[AuthDep],
)


@favorites_router.get("", response_model=list[PropertyFavoriteOut])
def list_favorites(
    user_email: str = "local-user",
    db: Session = DbDep,
):
    return list(
        db.execute(
            select(PropertyFavorite)
            .where(PropertyFavorite.user_email == user_email)
            .order_by(PropertyFavorite.created_at.desc())
        ).scalars().all()
    )


@favorites_router.post("/{property_id}", response_model=PropertyFavoriteOut)
def toggle_favorite(property_id: uuid.UUID, user_email: str = "local-user", db: Session = DbDep):
    """Toggle: if exists → remove; if not → add. Returns the favorite (added) or None (removed)."""
    if not db.get(Property, property_id):
        raise HTTPException(404, "Property not found")
    existing = db.execute(
        select(PropertyFavorite).where(
            PropertyFavorite.property_id == property_id,
            PropertyFavorite.user_email == user_email,
        )
    ).scalar_one_or_none()
    if existing:
        db.delete(existing)
        db.commit()
        return None
    fav = PropertyFavorite(property_id=property_id, user_email=user_email)
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return fav


@favorites_router.get("/check/{property_id}")
def is_favorite(property_id: uuid.UUID, user_email: str = "local-user", db: Session = DbDep):
    existing = db.execute(
        select(PropertyFavorite).where(
            PropertyFavorite.property_id == property_id,
            PropertyFavorite.user_email == user_email,
        )
    ).scalar_one_or_none()
    return {"is_favorite": existing is not None}


# ---------- Comparison ----------

compare_router = APIRouter(
    prefix="/compare",
    tags=["comparison"],
    dependencies=[AuthDep],
)


@compare_router.get("")
def compare_properties(
    ids: str = Query(..., description="Comma-separated property UUIDs (max 4)"),
    db: Session = DbDep,
):
    """Side-by-side comparison of up to 4 properties."""
    uuids = [u.strip() for u in ids.split(",") if u.strip()][:4]
    if len(uuids) < 2:
        raise HTTPException(400, "Provide at least 2 property IDs")
    rows = []
    for u in uuids:
        try:
            pid = uuid.UUID(u)
        except ValueError:
            raise HTTPException(400, f"Invalid UUID: {u}")
        p = db.get(Property, pid)
        if not p:
            raise HTTPException(404, f"Property not found: {u}")
        score = latest_score(db, p.id)
        rows.append({
            "id": str(p.id),
            "parcel_id": p.parcel_id,
            "address": p.address,
            "city": p.city,
            "state": p.state,
            "acreage": p.acreage,
            "zoning_code": p.zoning_code,
            "road_class": p.road_class,
            "landuse": p.landuse,
            "is_corner": p.is_corner,
            "is_signalized": p.is_signalized,
            "status": p.status,
            "acquisition_score": score.acquisition_score if score else None,
            "scores": {
                "traffic_score": score.traffic_score if score else None,
                "visibility_score": score.visibility_score if score else None,
                "accessibility_score": score.accessibility_score if score else None,
                "corner_value_score": score.corner_value_score if score else None,
                "population_score": score.population_score if score else None,
                "income_score": score.income_score if score else None,
                "competition_score": score.competition_score if score else None,
                "development_score": score.development_score if score else None,
                "confidence": score.confidence if score else None,
            },
            "owner": {
                "name": p.owner.owner_name if p.owner else None,
                "entity": p.owner.entity_name if p.owner else None,
                "confidence": p.owner.confidence if p.owner else None,
            },
        })
    return {"properties": rows}


# ---------- Saved Searches ----------

saved_searches_router = APIRouter(
    prefix="/saved-searches",
    tags=["saved-searches"],
    dependencies=[AuthDep],
)


@saved_searches_router.get("", response_model=list[SavedSearchOut])
def list_saved_searches(user_email: str = "local-user", db: Session = DbDep):
    return list(
        db.execute(
            select(SavedSearch)
            .where(SavedSearch.user_email == user_email)
            .order_by(SavedSearch.created_at.desc())
        ).scalars().all()
    )


@saved_searches_router.post("", response_model=SavedSearchOut)
def create_saved_search(body: SavedSearchCreate, user_email: str = "local-user", db: Session = DbDep):
    s = SavedSearch(
        name=body.name,
        description=body.description,
        filters=body.filters,
        alert_enabled=body.alert_enabled,
        user_email=user_email,
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@saved_searches_router.patch("/{search_id}", response_model=SavedSearchOut)
def update_saved_search(
    search_id: uuid.UUID,
    body: SavedSearchUpdate,
    db: Session = DbDep,
):
    s = db.get(SavedSearch, search_id)
    if not s:
        raise HTTPException(404, "Saved search not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@saved_searches_router.delete("/{search_id}")
def delete_saved_search(search_id: uuid.UUID, db: Session = DbDep):
    s = db.get(SavedSearch, search_id)
    if not s:
        raise HTTPException(404, "Saved search not found")
    db.delete(s)
    db.commit()
    return {"deleted": str(search_id)}
