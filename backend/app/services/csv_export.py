"""CSV export service for outreach batches (email / SMS / direct mail)."""
from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.audit_log import AuditLog
from app.db.models.outreach import Outreach
from app.db.models.owner import Owner
from app.db.models.property import Property


def export_outreach(
    db: Session,
    *,
    channel: str = "email",
    outreach_ids: Optional[list[uuid.UUID]] = None,
    user_email: str = "system",
) -> tuple[str, str]:
    """Export approved outreach rows to a CSV string.

    Returns (csv_content, batch_id).
    """
    q = select(Outreach, Property, Owner).join(
        Property, Outreach.property_id == Property.id
    ).outerjoin(
        Owner, Outreach.owner_id == Owner.id
    ).where(Outreach.status.in_(["approved", "exported"]))

    if channel:
        q = q.where(Outreach.channel == channel)

    if outreach_ids:
        q = q.where(Outreach.id.in_(outreach_ids))

    rows = db.execute(q).all()

    batch_id = f"exp-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"

    output = io.StringIO()
    if channel == "email":
        writer = csv.writer(output)
        writer.writerow(["to_email", "to_name", "subject", "body", "property_address", "outreach_id"])
        for o, p, own in rows:
            writer.writerow([
                own.email if own else "",
                own.owner_name if own else "",
                o.subject or "",
                o.body,
                p.address or p.parcel_id,
                str(o.id),
            ])
            _mark_exported(db, o, batch_id, user_email)
    elif channel == "sms":
        writer = csv.writer(output)
        writer.writerow(["to_phone", "message", "property_address", "outreach_id"])
        for o, p, own in rows:
            writer.writerow([
                own.phone if own else "",
                o.body[:160],
                p.address or p.parcel_id,
                str(o.id),
            ])
            _mark_exported(db, o, batch_id, user_email)
    else:  # direct_mail
        writer = csv.writer(output)
        writer.writerow(["name", "address_line1", "city_state_zip", "subject", "body", "outreach_id"])
        for o, p, own in rows:
            writer.writerow([
                own.owner_name if own else "",
                (own.mailing_address or "").split(",")[0] if own else "",
                (", ".join((own.mailing_address or "").split(",")[1:])).strip() if own else "",
                o.subject or "",
                o.body,
                str(o.id),
            ])
            _mark_exported(db, o, batch_id, user_email)

    db.add(AuditLog(
        user_email=user_email,
        action="outreach_export",
        target_type="batch",
        target_id=batch_id,
        payload={"channel": channel, "count": len(rows)},
    ))
    db.commit()

    return output.getvalue(), batch_id


def _mark_exported(db: Session, outreach: Outreach, batch_id: str, user_email: str) -> None:
    outreach.status = "exported"
    outreach.export_batch_id = batch_id
    if not outreach.approved_by:
        outreach.approved_by = user_email
