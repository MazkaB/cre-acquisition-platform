"""Scoring models: ScoringRun + PropertyScore."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from app.db.base import UUIDType
from app.db.base import JSONType
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPK

if TYPE_CHECKING:
    from app.db.models.property import Property


class ScoringRun(Base, UUIDPK):
    __tablename__ = "scoring_runs"

    name: Mapped[Optional[str]] = mapped_column(String(255))
    config: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    model_version: Mapped[Optional[str]] = mapped_column(String(64))

    scores: "Mapped[list[PropertyScore]]" = relationship("PropertyScore", back_populates="run")


class PropertyScore(Base, UUIDPK):
    __tablename__ = "property_scores"

    property_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType(), ForeignKey("properties.id"), index=True
    )
    scoring_run_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType(), ForeignKey("scoring_runs.id"), index=True
    )

    # Component scores (0-100)
    traffic_score: Mapped[Optional[float]] = mapped_column(Float)
    visibility_score: Mapped[Optional[float]] = mapped_column(Float)
    accessibility_score: Mapped[Optional[float]] = mapped_column(Float)
    corner_value_score: Mapped[Optional[float]] = mapped_column(Float)
    population_score: Mapped[Optional[float]] = mapped_column(Float)
    income_score: Mapped[Optional[float]] = mapped_column(Float)
    competition_score: Mapped[Optional[float]] = mapped_column(Float)
    development_score: Mapped[Optional[float]] = mapped_column(Float)

    # Composite
    acquisition_score: Mapped[float] = mapped_column(Float, index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    rationale: Mapped[Optional[str]] = mapped_column(Text)

    evidence: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    model_version: Mapped[Optional[str]] = mapped_column(String(64))
    scored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    run: "Mapped[ScoringRun]" = relationship("ScoringRun", back_populates="scores")
    property: "Mapped[Property]" = relationship("Property", back_populates="scores")
