"""Outreach + Campaigns + Export router."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.email_personalization import email_personalization_agent
from app.api.deps import AuthDep, DbDep
from app.db.models.campaign import Campaign
from app.db.models.outreach import Outreach
from app.db.models.owner import Owner
from app.db.models.property import Property
from app.schemas.outreach import (
    CampaignCreate,
    CampaignOut,
    ExportRequest,
    OutreachCreate,
    OutreachOut,
    OutreachUpdate,
)
from app.services.csv_export import export_outreach

router = APIRouter(prefix="/outreach", tags=["outreach"], dependencies=[AuthDep])
campaigns_router = APIRouter(prefix="/campaigns", tags=["campaigns"], dependencies=[AuthDep])


def _to_out(o: Outreach, db: Session) -> OutreachOut:
    prop = db.get(Property, o.property_id)
    owner = db.get(Owner, o.owner_id) if o.owner_id else None
    return OutreachOut(
        id=o.id,
        property_id=o.property_id,
        owner_id=o.owner_id,
        campaign_id=o.campaign_id,
        channel=o.channel,
        subject=o.subject,
        body=o.body,
        status=o.status,
        sequence_day=o.sequence_day,
        sequence_index=o.sequence_index,
        approved_by=o.approved_by,
        approved_at=o.approved_at,
        export_batch_id=o.export_batch_id,
        created_at=o.created_at,
        property_address=prop.address if prop else None,
        owner_name=owner.owner_name if owner else None,
    )


@router.get("")
def list_outreach(
    status: str | None = None,
    channel: str | None = None,
    limit: int = 200,
    db: Session = DbDep,
):
    stmt = select(Outreach).order_by(Outreach.created_at.desc()).limit(limit)
    if status:
        stmt = stmt.where(Outreach.status == status)
    if channel:
        stmt = stmt.where(Outreach.channel == channel)
    rows = db.execute(stmt).scalars().all()
    return [_to_out(o, db) for o in rows]


@router.get("/approvals")
def list_approvals(db: Session = DbDep):
    stmt = (
        select(Outreach)
        .where(Outreach.status == "pending_approval")
        .order_by(Outreach.created_at.desc())
    )
    rows = db.execute(stmt).scalars().all()
    return [_to_out(o, db) for o in rows]


@router.post("/personalize")
def personalize(body: OutreachCreate, db: Session = DbDep):
    prop = db.get(Property, body.property_id)
    if not prop:
        raise HTTPException(404, "Property not found")
    state = {
        "property_id": str(prop.id),
        "owner": (
            {"id": str(prop.owner_id), "owner_name": prop.owner.owner_name if prop.owner else None}
            if prop.owner_id else {}
        ),
        "scoring": {},
        "errors": [],
        "trace": [],
    }
    state = email_personalization_agent(state, db)
    email_drafts = state.get("email_drafts") or {}
    return {
        "outreach_id": email_drafts.get("id"),
        "status": email_drafts.get("status"),
    }


@router.patch("/{outreach_id}")
def update_outreach(outreach_id: uuid.UUID, body: OutreachUpdate, db: Session = DbDep):
    o = db.get(Outreach, outreach_id)
    if not o:
        raise HTTPException(404, "Outreach not found")
    if body.subject is not None:
        o.subject = body.subject
    if body.body is not None:
        o.body = body.body
    if body.status is not None:
        o.status = body.status
    db.add(o)
    db.commit()
    db.refresh(o)
    return _to_out(o, db)


@router.post("/{outreach_id}/approve")
def approve(outreach_id: uuid.UUID, user: str = "analyst", db: Session = DbDep):
    o = db.get(Outreach, outreach_id)
    if not o:
        raise HTTPException(404, "Outreach not found")
    o.status = "approved"
    o.approved_by = user
    o.approved_at = datetime.utcnow()
    db.add(o)
    db.commit()
    db.refresh(o)
    return _to_out(o, db)


@router.post("/{outreach_id}/reject")
def reject(outreach_id: uuid.UUID, db: Session = DbDep):
    o = db.get(Outreach, outreach_id)
    if not o:
        raise HTTPException(404, "Outreach not found")
    o.status = "rejected"
    db.add(o)
    db.commit()
    db.refresh(o)
    return _to_out(o, db)


@router.post("/export")
def export_csv(body: ExportRequest, db: Session = DbDep):
    csv_content, batch_id = export_outreach(
        db,
        channel=body.channel,
        outreach_ids=body.outreach_ids,
    )
    filename = f"outreach-{body.channel}-{batch_id}.csv"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{outreach_id}/send")
def send_email(outreach_id: uuid.UUID, db: Session = DbDep):
    """Send one outreach email via configured SMTP (BYOK). Requires email.provider=smtp in Settings."""
    from app.services.email_send import EmailSendError, send_outreach_email
    try:
        result = send_outreach_email(db, str(outreach_id))
        return result
    except EmailSendError as exc:
        raise HTTPException(400, str(exc))


@router.post("/send-batch")
def send_batch(body: dict = Body(...), db: Session = DbDep):
    """Send multiple emails via SMTP. Body: {"outreach_ids": ["uuid1", "uuid2"]}"""
    from app.services.email_send import send_batch
    ids = body.get("outreach_ids", [])
    if not isinstance(ids, list) or not ids:
        raise HTTPException(400, "outreach_ids must be a non-empty list")
    return send_batch(db, ids)


# ----- Campaigns -----

@campaigns_router.get("", response_model=list[CampaignOut])
def list_campaigns(db: Session = DbDep):
    rows = db.execute(select(Campaign).order_by(Campaign.created_at.desc())).scalars().all()
    return rows


@campaigns_router.post("", response_model=CampaignOut)
def create_campaign(body: CampaignCreate, db: Session = DbDep):
    c = Campaign(
        name=body.name,
        description=body.description,
        target_filter=body.target_filter,
        sequence=body.sequence or [],
        status="active",
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c
