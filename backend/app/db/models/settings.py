"""User/app settings — supports Bring Your Own Key (BYOK) for open-source.

Each row is a key/value pair. Sensitive values (API keys, SMTP passwords)
are stored encrypted-at-rest using Fernet symmetric encryption (optional
when SECRET_KEY is set; otherwise stored as plaintext for local dev).

This makes the platform open-source friendly: users plug in their own
keys for the providers they want (LLM, parcel data, email, voice) and
the platform picks them up at runtime.
"""
from __future__ import annotations

import uuid
from typing import Any, Optional

from sqlalchemy import DateTime, Float, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, JSONType, TimestampMixin, UUIDPK


class Setting(Base, UUIDPK, TimestampMixin):
    """Key/value setting. Keys are dot-namespaced (e.g. ``llm.gemini.api_key``)."""

    __tablename__ = "settings"

    # Dot-namespaced key, e.g. "llm.provider", "email.smtp_host"
    key: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)

    # Human-readable category for the settings UI
    category: Mapped[str] = mapped_column(String(64), default="general", index=True)

    # Stored value (stringified). Secrets are Fernet-encrypted if SECRET_KEY is set.
    value: Mapped[str] = mapped_column(Text, default="")

    # Type hint for the UI: "string" | "secret" | "int" | "float" | "bool" | "json"
    value_type: Mapped[str] = mapped_column(String(16), default="string")

    # True if value is sensitive (will be masked in API responses)
    is_secret: Mapped[bool] = mapped_column(default=False)

    # Display label + help text for UI
    label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    help_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Sort order within category
    sort_order: Mapped[int] = mapped_column(default=0)


Index("ix_settings_category", Setting.__table__.c.category)


# Default setting keys — applied on first run via seed_defaults().
# Maps key → (category, default_value, value_type, is_secret, label, help_text)
DEFAULT_SETTINGS: list[dict[str, Any]] = [
    # ---- LLM provider ----
    {
        "key": "llm.provider",
        "category": "LLM",
        "value": "vertex",
        "value_type": "string",
        "is_secret": False,
        "label": "LLM Provider",
        "help_text": "One of: vertex (Vertex AI), gemini (Gemini Developer API), openai (coming soon), anthropic (coming soon), offline",
        "sort_order": 1,
    },
    {
        "key": "llm.model",
        "category": "LLM",
        "value": "gemini-2.5-flash",
        "value_type": "string",
        "is_secret": False,
        "label": "LLM Model",
        "help_text": "Model ID, e.g. gemini-2.5-flash, gemini-2.5-pro, gpt-4o-mini",
        "sort_order": 2,
    },
    {
        "key": "llm.gemini.api_key",
        "category": "LLM",
        "value": "",
        "value_type": "secret",
        "is_secret": True,
        "label": "Gemini Developer API Key",
        "help_text": "Get one at https://aistudio.google.com/apikey — only used if provider=gemini",
        "sort_order": 3,
    },
    {
        "key": "llm.vertex.project",
        "category": "LLM",
        "value": "",
        "value_type": "string",
        "is_secret": False,
        "label": "Vertex AI Project ID",
        "help_text": "GCP project ID. Uses ADC from `gcloud auth application-default login`.",
        "sort_order": 4,
    },
    {
        "key": "llm.vertex.location",
        "category": "LLM",
        "value": "us-central1",
        "value_type": "string",
        "is_secret": False,
        "label": "Vertex AI Location",
        "help_text": "GCP region, e.g. us-central1, europe-west1",
        "sort_order": 5,
    },
    {
        "key": "llm.openai.api_key",
        "category": "LLM",
        "value": "",
        "value_type": "secret",
        "is_secret": True,
        "label": "OpenAI API Key",
        "help_text": "Get one at https://platform.openai.com/api-keys — used if provider=openai (coming soon)",
        "sort_order": 6,
    },
    {
        "key": "llm.anthropic.api_key",
        "category": "LLM",
        "value": "",
        "value_type": "secret",
        "is_secret": True,
        "label": "Anthropic API Key",
        "help_text": "Get one at https://console.anthropic.com — used if provider=anthropic (coming soon)",
        "sort_order": 7,
    },

    # ---- Parcel data ----
    {
        "key": "parcel.provider",
        "category": "Data Sources",
        "value": "osm",
        "value_type": "string",
        "is_secret": False,
        "label": "Parcel Data Provider",
        "help_text": "One of: osm (OpenStreetMap, free), regrid, attom, county",
        "sort_order": 10,
    },
    {
        "key": "parcel.regrid.api_key",
        "category": "Data Sources",
        "value": "",
        "value_type": "secret",
        "is_secret": True,
        "label": "Regrid API Key",
        "help_text": "Optional. Get one at https://regrid.com/api",
        "sort_order": 11,
    },
    {
        "key": "parcel.attom.api_key",
        "category": "Data Sources",
        "value": "",
        "value_type": "secret",
        "is_secret": True,
        "label": "ATTOM API Key",
        "help_text": "Optional. Get one at https://api.developer.attomdata.com",
        "sort_order": 12,
    },

    # ---- Email ----
    {
        "key": "email.provider",
        "category": "Outreach",
        "value": "csv",
        "value_type": "string",
        "is_secret": False,
        "label": "Email Provider",
        "help_text": "One of: csv (export only), smtp (live send), sendgrid (coming soon), mailgun (coming soon)",
        "sort_order": 20,
    },
    {
        "key": "email.smtp.host",
        "category": "Outreach",
        "value": "",
        "value_type": "string",
        "is_secret": False,
        "label": "SMTP Host",
        "help_text": "e.g. smtp.gmail.com",
        "sort_order": 21,
    },
    {
        "key": "email.smtp.port",
        "category": "Outreach",
        "value": "587",
        "value_type": "int",
        "is_secret": False,
        "label": "SMTP Port",
        "help_text": "587 (TLS) or 465 (SSL)",
        "sort_order": 22,
    },
    {
        "key": "email.smtp.username",
        "category": "Outreach",
        "value": "",
        "value_type": "string",
        "is_secret": False,
        "label": "SMTP Username",
        "help_text": "Usually your full email address",
        "sort_order": 23,
    },
    {
        "key": "email.smtp.password",
        "category": "Outreach",
        "value": "",
        "value_type": "secret",
        "is_secret": True,
        "label": "SMTP Password",
        "help_text": "App-specific password recommended (e.g. Gmail App Password)",
        "sort_order": 24,
    },
    {
        "key": "email.from_address",
        "category": "Outreach",
        "value": "",
        "value_type": "string",
        "is_secret": False,
        "label": "From Email Address",
        "help_text": "Sender address shown to recipients",
        "sort_order": 25,
    },
    {
        "key": "email.from_name",
        "category": "Outreach",
        "value": "Acquisitions Team",
        "value_type": "string",
        "is_secret": False,
        "label": "From Display Name",
        "sort_order": 26,
    },

    # ---- Voice / SMS ----
    {
        "key": "voice.enabled",
        "category": "Outreach",
        "value": "false",
        "value_type": "bool",
        "is_secret": False,
        "label": "Enable Live Voice Calls",
        "help_text": "When false, voice agent only generates scripts (no live calls).",
        "sort_order": 30,
    },
    {
        "key": "twilio.account_sid",
        "category": "Outreach",
        "value": "",
        "value_type": "secret",
        "is_secret": True,
        "label": "Twilio Account SID",
        "help_text": "Optional. Required only for live SMS/voice.",
        "sort_order": 31,
    },
    {
        "key": "twilio.auth_token",
        "category": "Outreach",
        "value": "",
        "value_type": "secret",
        "is_secret": True,
        "label": "Twilio Auth Token",
        "help_text": "Optional. Required only for live SMS/voice.",
        "sort_order": 32,
    },
    {
        "key": "twilio.from_number",
        "category": "Outreach",
        "value": "",
        "value_type": "string",
        "is_secret": False,
        "label": "Twilio From Number",
        "help_text": "E.164 format, e.g. +15551234567",
        "sort_order": 33,
    },

    # ---- Scoring weights ----
    {
        "key": "scoring.weights",
        "category": "Scoring",
        "value": '{"traffic": 0.20, "visibility": 0.10, "accessibility": 0.15, "corner_value": 0.10, "population": 0.10, "income": 0.10, "competition": 0.05, "development": 0.20}',
        "value_type": "json",
        "is_secret": False,
        "label": "Scoring Weights (JSON)",
        "help_text": "Weights must sum to 1.0. Used by Property Scoring Agent.",
        "sort_order": 40,
    },
    {
        "key": "scoring.threshold",
        "category": "Scoring",
        "value": "60",
        "value_type": "int",
        "is_secret": False,
        "label": "Outreach Threshold",
        "help_text": "Properties scoring below this are skipped for outreach.",
        "sort_order": 41,
    },

    # ---- Pipeline behavior ----
    {
        "key": "pipeline.default_bbox",
        "category": "Pipeline",
        "value": "-111.979,33.341,-111.899,33.401",
        "value_type": "string",
        "is_secret": False,
        "label": "Default Search BBox",
        "help_text": "min_lng,min_lat,max_lng,max_lat (Tempe AZ by default)",
        "sort_order": 50,
    },
    {
        "key": "pipeline.dnc_scrub",
        "category": "Pipeline",
        "value": "true",
        "value_type": "bool",
        "is_secret": False,
        "label": "Scrub DNC Numbers",
        "help_text": "Skip phone outreach for DNC-listed owners (TCPA compliance).",
        "sort_order": 51,
    },
]
