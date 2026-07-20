"""Initial schema with PostGIS.

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-19
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis_topology")

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("user_email", sa.String(255), nullable=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("target_type", sa.String(64), nullable=True),
        sa.Column("target_id", sa.String(128), nullable=True),
        sa.Column("payload", postgresql.JSONB, nullable=True),
        sa.Column("note", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])

    op.create_table(
        "properties",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("parcel_id", sa.String(128), nullable=False, unique=True),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("address", sa.Text, nullable=True),
        sa.Column("city", sa.String(128), nullable=True),
        sa.Column("state", sa.String(64), nullable=True),
        sa.Column("county", sa.String(128), nullable=True),
        sa.Column("zip", sa.String(16), nullable=True),
        sa.Column("geom", Geometry(geometry_type="POINT", srid=4326), nullable=False),
        sa.Column("parcel_geom", Geometry(geometry_type="POLYGON", srid=4326), nullable=True),
        sa.Column("acreage_m2", sa.Float, nullable=True),
        sa.Column("acreage", sa.Float, nullable=True),
        sa.Column("zoning_code", sa.String(64), nullable=True),
        sa.Column("zoning_raw_text", sa.Text, nullable=True),
        sa.Column("road_class", sa.String(64), nullable=True),
        sa.Column("landuse", sa.String(64), nullable=True),
        sa.Column("is_corner", sa.Boolean, nullable=True),
        sa.Column("is_signalized", sa.Boolean, nullable=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["owners.id"], use_alter=True, name="fk_properties_owner"),
    )
    op.create_index("ix_properties_parcel_id", "properties", ["parcel_id"], unique=True)
    op.create_index("ix_properties_status", "properties", ["status"])
    op.execute("CREATE INDEX ix_properties_geom_gist ON properties USING GIST (geom)")

    op.create_table(
        "owners",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("property_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_name", sa.String(255), nullable=True),
        sa.Column("entity_name", sa.String(255), nullable=True),
        sa.Column("registered_agent", sa.String(255), nullable=True),
        sa.Column("mailing_address", sa.Text, nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("phone", sa.String(64), nullable=True),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("simulated", sa.Boolean, nullable=False),
        sa.Column("confidence", sa.Float, nullable=False),
        sa.Column("linkedin", sa.Text, nullable=True),
        sa.Column("website", sa.Text, nullable=True),
        sa.Column("business_size", sa.String(64), nullable=True),
        sa.Column("portfolio_notes", postgresql.JSONB, nullable=True),
        sa.Column("dnc_listed", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["property_id"], ["properties.id"], name="fk_owners_property"),
    )
    op.create_index("ix_owners_property_id", "owners", ["property_id"])
    op.create_index("ix_owners_email", "owners", ["email"])

    # Now that owners exists, add the FK constraint reference
    op.create_foreign_key(
        "fk_properties_owner", "properties", "owners", ["owner_id"], ["id"]
    )

    op.create_table(
        "scoring_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=True),
        sa.Column("config", postgresql.JSONB, nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("model_version", sa.String(64), nullable=True),
    )

    op.create_table(
        "property_scores",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("property_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("scoring_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("traffic_score", sa.Float, nullable=True),
        sa.Column("visibility_score", sa.Float, nullable=True),
        sa.Column("accessibility_score", sa.Float, nullable=True),
        sa.Column("corner_value_score", sa.Float, nullable=True),
        sa.Column("population_score", sa.Float, nullable=True),
        sa.Column("income_score", sa.Float, nullable=True),
        sa.Column("competition_score", sa.Float, nullable=True),
        sa.Column("development_score", sa.Float, nullable=True),
        sa.Column("acquisition_score", sa.Float, nullable=False),
        sa.Column("confidence", sa.Float, nullable=False),
        sa.Column("rationale", sa.Text, nullable=True),
        sa.Column("evidence", postgresql.JSONB, nullable=True),
        sa.Column("model_version", sa.String(64), nullable=True),
        sa.Column("scored_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["property_id"], ["properties.id"], name="fk_scores_property"),
        sa.ForeignKeyConstraint(["scoring_run_id"], ["scoring_runs.id"], name="fk_scores_run"),
    )
    op.create_index("ix_property_scores_property_id", "property_scores", ["property_id"])
    op.create_index("ix_property_scores_acquisition_score", "property_scores", ["acquisition_score"])
    op.create_index("ix_property_scores_scored_at", "property_scores", ["scored_at"])

    op.create_table(
        "campaigns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("target_filter", postgresql.JSONB, nullable=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("sequence", postgresql.JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_campaigns_name", "campaigns", ["name"])

    op.create_table(
        "outreach",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("property_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("campaign_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("channel", sa.String(16), nullable=False),
        sa.Column("subject", sa.String(255), nullable=True),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("sequence_day", sa.Integer, nullable=False),
        sa.Column("sequence_index", sa.Integer, nullable=False),
        sa.Column("approved_by", sa.String(255), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("export_batch_id", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["property_id"], ["properties.id"], name="fk_outreach_property"),
        sa.ForeignKeyConstraint(["owner_id"], ["owners.id"], name="fk_outreach_owner"),
        sa.ForeignKeyConstraint(["campaign_id"], ["campaigns.id"], name="fk_outreach_campaign"),
    )
    op.create_index("ix_outreach_property_id", "outreach", ["property_id"])
    op.create_index("ix_outreach_status", "outreach", ["status"])
    op.create_index("ix_outreach_export_batch_id", "outreach", ["export_batch_id"])

    op.create_table(
        "calls",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("property_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("transcript", sa.Text, nullable=True),
        sa.Column("summary", sa.Text, nullable=True),
        sa.Column("disposition", sa.String(64), nullable=True),
        sa.Column("details", postgresql.JSONB, nullable=True),
        sa.Column("simulated", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["property_id"], ["properties.id"], name="fk_calls_property"),
        sa.ForeignKeyConstraint(["owner_id"], ["owners.id"], name="fk_calls_owner"),
    )
    op.create_index("ix_calls_property_id", "calls", ["property_id"])

    op.create_table(
        "agent_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_name", sa.String(64), nullable=False),
        sa.Column("property_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("input", postgresql.JSONB, nullable=True),
        sa.Column("output", postgresql.JSONB, nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("llm_tokens_in", sa.Integer, nullable=True),
        sa.Column("llm_tokens_out", sa.Integer, nullable=True),
        sa.Column("cost_usd", sa.Float, nullable=True),
        sa.Column("latency_ms", sa.Integer, nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_agent_runs_agent_name", "agent_runs", ["agent_name"])
    op.create_index("ix_agent_runs_status", "agent_runs", ["status"])
    op.create_index("ix_agent_runs_started_at", "agent_runs", ["started_at"])


def downgrade() -> None:
    for tbl in (
        "agent_runs",
        "calls",
        "outreach",
        "campaigns",
        "property_scores",
        "scoring_runs",
        "owners",
        "properties",
        "audit_logs",
        "users",
    ):
        op.drop_table(tbl)
