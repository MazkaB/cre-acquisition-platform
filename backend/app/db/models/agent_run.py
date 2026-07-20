"""AgentRun ORM model — execution trace for every agent call."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, Float, Integer, String, Text
from app.db.base import UUIDType
from app.db.base import JSONType
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPK


class AgentRun(Base, UUIDPK):
    __tablename__ = "agent_runs"

    agent_name: Mapped[str] = mapped_column(String(64), index=True)
    property_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUIDType(), index=True)

    input: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    output: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)

    status: Mapped[str] = mapped_column(String(16), default="running", index=True)
    # running | success | failed
    error: Mapped[Optional[str]] = mapped_column(Text)

    llm_tokens_in: Mapped[Optional[int]] = mapped_column(Integer)
    llm_tokens_out: Mapped[Optional[int]] = mapped_column(Integer)
    cost_usd: Mapped[Optional[float]] = mapped_column(Float)

    latency_ms: Mapped[Optional[int]] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
