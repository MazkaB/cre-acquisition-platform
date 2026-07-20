"""Property ORM model (PostGIS-enabled)."""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, Float, ForeignKey, Index, String, Text
from app.db.base import UUIDType
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, GeometryType, TimestampMixin, UUIDPK

if TYPE_CHECKING:
    from app.db.models.owner import Owner
    from app.db.models.outreach import Outreach
    from app.db.models.scoring_run import PropertyScore


class Property(Base, UUIDPK, TimestampMixin):
    __tablename__ = "properties"

    parcel_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    source: Mapped[str] = mapped_column(String(32), default="osm")

    # Address
    address: Mapped[Optional[str]] = mapped_column(Text)
    city: Mapped[Optional[str]] = mapped_column(String(128))
    state: Mapped[Optional[str]] = mapped_column(String(64))
    county: Mapped[Optional[str]] = mapped_column(String(128))
    zip: Mapped[Optional[str]] = mapped_column(String(16))

    # Geometry (SRID 4326). On SQLite this is stored as TEXT (WKT).
    # Postgres-side: native geometry(Point, 4326).
    geom: Mapped[object] = mapped_column(
        GeometryType(geometry_type="POINT", srid=4326), index=True
    )
    parcel_geom: Mapped[Optional[object]] = mapped_column(
        GeometryType(geometry_type="POLYGON", srid=4326), nullable=True
    )

    # Physical attributes
    acreage_m2: Mapped[Optional[float]] = mapped_column(Float)
    acreage: Mapped[Optional[float]] = mapped_column(Float)
    zoning_code: Mapped[Optional[str]] = mapped_column(String(64))
    zoning_raw_text: Mapped[Optional[str]] = mapped_column(Text)
    road_class: Mapped[Optional[str]] = mapped_column(String(64))
    landuse: Mapped[Optional[str]] = mapped_column(String(64))

    # Geometry-derived flags
    is_corner: Mapped[Optional[bool]] = mapped_column(Boolean)
    is_signalized: Mapped[Optional[bool]] = mapped_column(Boolean, default=False)

    # Lifecycle
    status: Mapped[str] = mapped_column(String(32), default="discovered", index=True)

    # Optional pointer to "current" owner (denormalized convenience FK).
    # NOTE: Owner itself has property_id pointing back via a separate
    # one-to-many relationship (one property → many owner records over time).
    # This column is NOT back_populates'd with Owner.property to avoid a
    # circular many-to-one conflict.
    owner_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUIDType(), ForeignKey("owners.id", use_alter=True), nullable=True
    )

    owner: "Mapped[Optional[Owner]]" = relationship(
        "Owner", foreign_keys=[owner_id], post_update=True
    )
    scores: "Mapped[list[PropertyScore]]" = relationship(
        "PropertyScore", back_populates="property"
    )
    outreach: "Mapped[list[Outreach]]" = relationship(
        "Outreach", back_populates="property"
    )


# Spatial index — Postgres only (GiST on geometry). Skipped on SQLite.
Index(
    "ix_properties_geom_gist",
    Property.__table__.c.geom,
    postgresql_using="gist",
)
