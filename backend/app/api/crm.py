"""CRM router — pipeline Kanban + activity timeline."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import AuthDep, DbDep
from app.db.models.audit_log import AuditLog
from app.db.models.property import Property
from app.services.geo import latest_score

router = APIRouter(prefix="/crm", tags=["crm"], dependencies=[AuthDep])


_LIFECYCLE = [
    "discovered",
    "analyzing",
    "qualified",
    "contacted",
    "interested",
    "negotiating",
    "under_contract",
    "closed",
]


@router.get("/pipeline")
def pipeline(db: Session = DbDep):
    """Group properties by lifecycle status with latest score."""
    cols: dict[str, list[dict]] = {s: [] for s in _LIFECYCLE}
    rows = db.execute(select(Property)).scalars().all()
    for p in rows:
        score = latest_score(db, p.id)
        cols.setdefault(p.status or "discovered", []).append({
            "id": str(p.id),
            "parcel_id": p.parcel_id,
            "address": p.address,
            "city": p.city,
            "state": p.state,
            "acquisition_score": score.acquisition_score if score else None,
        })
    return {"columns": [{"status": s, "items": cols.get(s, [])} for s in _LIFECYCLE]}


@router.get("/activity")
def activity(limit: int = 100, db: Session = DbDep):
    rows = (
        db.execute(
            select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(r.id),
            "action": r.action,
            "target_type": r.target_type,
            "target_id": r.target_id,
            "payload": r.payload,
            "note": r.note,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/summary")
def summary(db: Session = DbDep):
    counts = {}
    for s in _LIFECYCLE:
        counts[s] = db.scalar(
            select(func.count(Property.id)).where(Property.status == s)
        ) or 0
    return {"status_counts": counts}
