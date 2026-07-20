"""Add BYOK settings + property notes/favorites + saved searches.

Revision ID: 0002_byok
Revises: 0001_initial
Create Date: 2026-07-20
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002_byok"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # settings table
    op.create_table(
        "settings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("key", sa.String(128), nullable=False, unique=True),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("value", sa.Text, nullable=False),
        sa.Column("value_type", sa.String(16), nullable=False),
        sa.Column("is_secret", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("label", sa.String(255), nullable=True),
        sa.Column("help_text", sa.Text, nullable=True),
        sa.Column("sort_order", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_settings_key", "settings", ["key"], unique=True)
    op.create_index("ix_settings_category", "settings", ["category"])

    # property_notes
    op.create_table(
        "property_notes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("property_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False, server_default="note"),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("author", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["property_id"], ["properties.id"], name="fk_notes_property"),
    )
    op.create_index("ix_property_notes_property_id", "property_notes", ["property_id"])
    op.create_index("ix_property_notes_kind", "property_notes", ["kind"])

    # property_favorites
    op.create_table(
        "property_favorites",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("property_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_email", sa.String(255), nullable=False, server_default="local-user"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["property_id"], ["properties.id"], name="fk_fav_property"),
    )
    op.create_index("ix_property_favorites_property_id", "property_favorites", ["property_id"])
    op.create_index("ix_property_favorites_user_email", "property_favorites", ["user_email"])
    op.create_unique_constraint(
        "uq_property_favorites_property_user",
        "property_favorites",
        ["property_id", "user_email"],
    )

    # saved_searches
    op.create_table(
        "saved_searches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("filters", postgresql.JSONB, nullable=False),
        sa.Column("alert_enabled", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("last_run_at", sa.String(64), nullable=True),
        sa.Column("last_match_count", sa.Integer, nullable=True),
        sa.Column("user_email", sa.String(255), nullable=False, server_default="local-user"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_saved_searches_user_email", "saved_searches", ["user_email"])


def downgrade() -> None:
    for tbl in ("saved_searches", "property_favorites", "property_notes", "settings"):
        op.drop_table(tbl)
