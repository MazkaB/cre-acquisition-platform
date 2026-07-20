"""SQLAlchemy declarative base + common mixins."""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String, Text, TypeDecorator, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import settings


class JSONType(TypeDecorator):
    """Cross-dialect JSON type: uses JSONB on Postgres, JSON on SQLite.

    SQLite gained native JSON support in 3.38 so this works fine.
    """

    impl = JSON
    cache_ok = True

    def __init__(self, **kwargs):  # noqa: D401
        super().__init__()
        self.kwargs = kwargs

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import JSONB

            return dialect.type_descriptor(JSONB(**self.kwargs))
        return dialect.type_descriptor(JSON())


class GeometryType(TypeDecorator):
    """Geometry fallback for SQLite (no SpatiaLite required).

    - On Postgres: returns the real geoalchemy2.Geometry type.
    - On SQLite: stores WKT/wkb as TEXT. We never use spatial SQL in tests.
    """

    impl = Text
    cache_ok = True

    def __init__(self, geometry_type="POINT", srid=4326, **kwargs):
        super().__init__()
        self.geometry_type = geometry_type
        self.srid = srid
        self.kwargs = kwargs

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from geoalchemy2 import Geometry

            return dialect.type_descriptor(
                Geometry(geometry_type=self.geometry_type, srid=self.srid, **self.kwargs)
            )
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        """On SQLite: store WKT string. Accepts WKTElement, WKT string, or None."""
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value  # let Postgres + geoalchemy2 handle it
        # SQLite path
        # geoalchemy2 WKTElement exposes .desc (e.g. "POINT(lng lat)")
        desc = getattr(value, "desc", None)
        if desc:
            return desc
        if isinstance(value, str):
            return value
        return str(value)

    def process_result_value(self, value, dialect):
        return value


class UUIDType(TypeDecorator):
    """Cross-dialect UUID: native UUID on Postgres, TEXT(36) elsewhere."""

    impl = String
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import UUID as PG_UUID

            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return value
        try:
            return uuid.UUID(str(value))
        except (ValueError, AttributeError):
            return value


class Base(DeclarativeBase):
    """Project-wide declarative base.

    `__allow_unmapped__ = True` lets us use plain string type annotations on
    relationship attributes (e.g. ``property: "Property"``) without forcing
    every annotation to be ``Mapped[...]``. This keeps the model files concise.
    """

    __allow_unmapped__ = True


class UUIDPK:
    """Mixin providing a UUID primary key."""

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType(),
        primary_key=True,
        default=uuid.uuid4,
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
