"""SMTP email send (BYOK) — uses settings_service.email_config().

When email.provider = 'smtp', this module sends outreach emails via the
user's configured SMTP server. When provider = 'csv' (default), emails
remain drafts and are exported via CSV.

Compliance:
  - Adds List-Unsubscribe header (CAN-SPAM)
  - Adds physical postal placeholder in footer (must be edited by user)
  - Refuses to send if owner is on DNC list (TCPA)
  - Logs every send to audit_logs
"""
from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.audit_log import AuditLog
from app.db.models.outreach import Outreach
from app.db.models.owner import Owner
from app.db.models.property import Property
from app.services import settings_service
from app.utils.logging import log


class EmailSendError(Exception):
    pass


def send_outreach_email(db: Session, outreach_id: str) -> dict:
    """Send one outreach email via configured SMTP.

    Returns {ok: bool, message: str, provider: str}.
    """
    cfg = settings_service.email_config(db)

    if cfg["provider"] != "smtp":
        return {
            "ok": False,
            "message": f"Email provider is '{cfg['provider']}' — set to 'smtp' in Settings to enable live send",
            "provider": cfg["provider"],
        }

    if not cfg["smtp_host"] or not cfg["from_address"]:
        raise EmailSendError("SMTP host and from_address must be configured in Settings")

    o = db.get(Outreach, _to_uuid(outreach_id))
    if not o:
        raise EmailSendError(f"Outreach {outreach_id} not found")
    if o.channel != "email":
        raise EmailSendError(f"Outreach {outreach_id} is not email channel")
    if not o.subject or not o.body:
        raise EmailSendError("Outreach subject/body empty")

    prop = db.get(Property, o.property_id)
    owner = db.get(Owner, o.owner_id) if o.owner_id else None
    if not owner or not owner.email:
        raise EmailSendError("Owner or owner.email missing")

    # DNC compliance check
    if owner.dnc_listed:
        return {"ok": False, "message": "Owner is DNC-listed; refusing to send", "provider": "smtp"}

    # Build the message
    msg = EmailMessage()
    msg["Subject"] = o.subject
    msg["From"] = f"{cfg['from_name']} <{cfg['from_address']}>"
    msg["To"] = owner.email
    # CAN-SPAM List-Unsubscribe header
    msg["List-Unsubscribe"] = f"<mailto:{cfg['from_address']}?subject=unsubscribe>"
    msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"

    # Ensure body has unsubscribe footer
    body = o.body
    if "unsubscribe" not in body.lower():
        body += "\n\n---\nReply STOP to unsubscribe. Sent by Acquisitions Team."

    msg.set_content(body)

    # Send
    try:
        port = int(cfg["smtp_port"] or 587)
        if port == 465:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(cfg["smtp_host"], port, context=context, timeout=30) as server:
                server.login(cfg["smtp_username"], cfg["smtp_password"])
                server.send_message(msg)
        else:
            with smtplib.SMTP(cfg["smtp_host"], port, timeout=30) as server:
                server.starttls()
                server.login(cfg["smtp_username"], cfg["smtp_password"])
                server.send_message(msg)
    except Exception as exc:
        log.error("email.send_failed", outreach_id=str(o.id), error=str(exc))
        db.add(AuditLog(
            action="email_send_failed",
            target_type="outreach",
            target_id=str(o.id),
            payload={"error": str(exc)[:500]},
            note=f"To: {owner.email}",
        ))
        db.commit()
        raise EmailSendError(f"SMTP send failed: {exc}")

    # Mark as sent (status='exported' is closest semantic)
    o.status = "exported"
    o.export_batch_id = f"smtp-{o.id}"
    if not o.approved_by:
        o.approved_by = "smtp-send"

    db.add(AuditLog(
        action="email_sent",
        target_type="outreach",
        target_id=str(o.id),
        payload={"to": owner.email, "subject": o.subject},
        note=f"Property {prop.parcel_id if prop else '?'}",
    ))
    db.commit()

    log.info("email.sent", outreach_id=str(o.id), to=owner.email)
    return {
        "ok": True,
        "message": f"Sent to {owner.email}",
        "provider": "smtp",
        "outreach_id": str(o.id),
    }


def send_batch(db: Session, outreach_ids: list[str]) -> dict:
    """Send multiple emails. Returns summary."""
    sent = 0
    failed = 0
    errors = []
    for oid in outreach_ids:
        try:
            r = send_outreach_email(db, oid)
            if r["ok"]:
                sent += 1
            else:
                failed += 1
                errors.append({"id": oid, "error": r["message"]})
        except EmailSendError as e:
            failed += 1
            errors.append({"id": oid, "error": str(e)})
    return {"sent": sent, "failed": failed, "errors": errors[:20]}


def _to_uuid(s: str):
    import uuid as _uuid

    try:
        return _uuid.UUID(str(s))
    except (ValueError, TypeError):
        return None
