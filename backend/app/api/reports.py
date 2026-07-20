"""Reports router."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.reporting import reporting_agent
from app.api.deps import AuthDep, DbDep

router = APIRouter(prefix="/reports", tags=["reports"], dependencies=[AuthDep])


@router.get("/daily")
def daily(db: Session = DbDep):
    slice_out = reporting_agent({"errors": [], "trace": []}, db)
    return slice_out.get("report", {})
