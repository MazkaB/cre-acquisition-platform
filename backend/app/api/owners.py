"""Owners router."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import AuthDep, DbDep
from app.db.models.owner import Owner
from app.schemas.owner import OwnerOut

router = APIRouter(prefix="/owners", tags=["owners"], dependencies=[AuthDep])


@router.get("")
def list_owners(property_id: uuid.UUID | None = None, db: Session = DbDep):
    stmt = select(Owner).order_by(Owner.created_at.desc()).limit(200)
    if property_id:
        stmt = stmt.where(Owner.property_id == property_id)
    rows = db.execute(stmt).scalars().all()
    return [
        OwnerOut(
            id=o.id,
            property_id=o.property_id,
            owner_name=o.owner_name,
            entity_name=o.entity_name,
            registered_agent=o.registered_agent,
            mailing_address=o.mailing_address,
            email=o.email,
            phone=o.phone,
            source=o.source,
            simulated=o.simulated,
            confidence=o.confidence,
            linkedin=o.linkedin,
            website=o.website,
            business_size=o.business_size,
            portfolio_notes=o.portfolio_notes,
            dnc_listed=o.dnc_listed,
            created_at=o.created_at,
        )
        for o in rows
    ]


@router.get("/{owner_id}", response_model=OwnerOut)
def get_owner(owner_id: uuid.UUID, db: Session = DbDep):
    o = db.get(Owner, owner_id)
    if not o:
        raise HTTPException(404, "Owner not found")
    return OwnerOut(
        id=o.id,
        property_id=o.property_id,
        owner_name=o.owner_name,
        entity_name=o.entity_name,
        registered_agent=o.registered_agent,
        mailing_address=o.mailing_address,
        email=o.email,
        phone=o.phone,
        source=o.source,
        simulated=o.simulated,
        confidence=o.confidence,
        linkedin=o.linkedin,
        website=o.website,
        business_size=o.business_size,
        portfolio_notes=o.portfolio_notes,
        dnc_listed=o.dnc_listed,
        created_at=o.created_at,
    )
