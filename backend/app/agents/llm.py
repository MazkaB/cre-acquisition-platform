"""Gemini LLM client wrapper (Vertex AI primary, Gemini Developer API fallback).

Provides a single `generate()` function used by all 14 agents. Returns:
- content (parsed JSON if response_schema provided)
- tokens_in, tokens_out, latency_ms

Two modes:
1. **Vertex AI** (default, recommended): uses Application Default Credentials
   from `gcloud auth application-default login`. No API key required.
2. **Gemini Developer API** (fallback): uses GEMINI_API_KEY.
3. **Offline stub**: deterministic JSON when neither is configured (dev/demo).
"""
from __future__ import annotations

import json
import time
from typing import Any, Optional

from pydantic import BaseModel

from app.config import settings
from app.utils.logging import log

# google-genai SDK
try:
    from google import genai  # type: ignore
    from google.genai import types as gtypes  # type: ignore
    GENAI_AVAILABLE = True
except ImportError:  # pragma: no cover
    GENAI_AVAILABLE = False
    genai = None  # type: ignore
    gtypes = None  # type: ignore


_client = None


def _get_client():
    """Build a genai.Client. Tries Vertex AI first (ADC), then API key.

    BYOK: prefers settings from DB (settings_service.llm_config), falls back
    to env vars / .env file.
    """
    global _client, _client_signature
    if _client is not None:
        return _client
    if not GENAI_AVAILABLE:
        raise RuntimeError("google-genai SDK not installed")

    # BYOK: read from DB if available (without crashing on missing table —
    # e.g. during fresh init before migration runs)
    cfg = _byok_config()

    if cfg["provider"] == "vertex" and cfg.get("vertex_project"):
        _client = genai.Client(
            vertexai=True,
            project=cfg["vertex_project"],
            location=cfg.get("vertex_location", "us-central1"),
        )
        log.info(
            "llm.vertex_initialized",
            source=cfg.get("_source", "env"),
            project=cfg["vertex_project"],
            location=cfg.get("vertex_location", "us-central1"),
        )
        return _client

    if cfg["provider"] == "gemini" and cfg.get("gemini_api_key"):
        _client = genai.Client(api_key=cfg["gemini_api_key"])
        log.info("llm.apikey_initialized", source=cfg.get("_source", "env"), model=cfg["model"])
        return _client

    # Provider configured but key missing → raise (no fallback to env)
    raise RuntimeError(
        f"LLM provider '{cfg['provider']}' selected but credentials incomplete. "
        f"Configure in /api/v1/settings (UI: Settings page)."
    )


def _byok_config() -> dict:
    """Read LLM config from DB settings (BYOK). Falls back to env on errors."""
    from app.config import settings as app_settings

    # Try DB read; if anything fails (table not migrated, no DB, etc.),
    # fall back to env-based config.
    try:
        from app.db.session import SessionLocal
        from app.services.settings_service import llm_config

        db = SessionLocal()
        try:
            cfg = llm_config(db)
            cfg["_source"] = "db"
            return cfg
        finally:
            db.close()
    except Exception as exc:
        log.debug("llm.byok_fallback_to_env", error=str(exc)[:100])

    # Env fallback
    provider = "vertex" if getattr(app_settings, "use_vertex", False) and getattr(app_settings, "vertex_project", "") else (
        "gemini" if app_settings.gemini_api_key else "offline"
    )
    return {
        "_source": "env",
        "provider": provider,
        "model": app_settings.gemini_model or "gemini-2.5-flash",
        "gemini_api_key": app_settings.gemini_api_key or "",
        "vertex_project": getattr(app_settings, "vertex_project", "") or "",
        "vertex_location": getattr(app_settings, "vertex_location", "us-central1"),
        "openai_api_key": "",
        "anthropic_api_key": "",
    }


class LLMResponse(BaseModel):
    text: str = ""
    parsed: Optional[Any] = None
    tokens_in: int = 0
    tokens_out: int = 0
    latency_ms: int = 0
    model: str = ""


_SYSTEM_INSTRUCTION = (
    "You are a specialized AI agent inside a Commercial Real Estate Acquisition Platform. "
    "Always respond with strict JSON matching the requested schema. "
    "If uncertain, prefer conservative numeric scores. "
    "Never invent false specificity (e.g., real phone numbers) — use placeholders when data is unknown."
)


def _llm_available() -> bool:
    """Returns True if any LLM provider is configured (BYOK from DB or env)."""
    if not GENAI_AVAILABLE:
        return False
    try:
        cfg = _byok_config()
        if cfg["provider"] == "vertex" and cfg.get("vertex_project"):
            return True
        if cfg["provider"] == "gemini" and cfg.get("gemini_api_key"):
            return True
        return False
    except Exception:
        # Fallback to env check
        if settings.use_vertex and settings.vertex_project:
            return True
        return bool(settings.gemini_api_key)


def _current_model() -> str:
    """Resolve the current model ID (from DB settings or env)."""
    try:
        cfg = _byok_config()
        return cfg.get("model") or settings.gemini_model or "gemini-2.5-flash"
    except Exception:
        return settings.gemini_model or "gemini-2.5-flash"


def generate(
    prompt: str,
    *,
    response_schema: Optional[dict] = None,
    images: Optional[list[bytes]] = None,
    temperature: float = 0.3,
    max_output_tokens: int = 2048,
) -> LLMResponse:
    """Call Gemini once. Falls back to a deterministic stub when LLM unavailable."""
    started = time.time()

    if not _llm_available():
        # Deterministic fallback for offline runs.
        log.warning("llm.fallback_used", reason="no vertex or api key")
        text = _offline_fallback(prompt)
        return LLMResponse(
            text=text,
            parsed=_safe_json(text),
            tokens_in=0,
            tokens_out=0,
            latency_ms=int((time.time() - started) * 1000),
            model="offline-stub",
        )

    client = _get_client()

    parts: list[Any] = []
    if images:
        for img in images:
            parts.append(_inline_image_part(img))
    parts.append(prompt)

    config_kwargs: dict[str, Any] = {
        "temperature": temperature,
        "max_output_tokens": max_output_tokens,
        "system_instruction": _SYSTEM_INSTRUCTION,
    }
    if response_schema:
        config_kwargs["response_mime_type"] = "application/json"
        config_kwargs["response_schema"] = response_schema

    try:
        response = client.models.generate_content(
            model=_current_model(),
            contents=parts,
            config=gtypes.GenerateContentConfig(**config_kwargs) if gtypes else None,
        )
    except Exception as exc:  # pragma: no cover
        log.error("llm.error", error=str(exc)[:500])
        text = _offline_fallback(prompt)
        return LLMResponse(
            text=text,
            parsed=_safe_json(text),
            tokens_in=0,
            tokens_out=0,
            latency_ms=int((time.time() - started) * 1000),
            model=f"error:{type(exc).__name__}",
        )

    text_out = getattr(response, "text", "") or ""
    usage = getattr(response, "usage_metadata", None)
    tokens_in = getattr(usage, "prompt_token_count", 0) or 0
    tokens_out = getattr(usage, "candidates_token_count", 0) or 0

    latency_ms = int((time.time() - started) * 1000)

    return LLMResponse(
        text=text_out,
        parsed=_safe_json(text_out),
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        latency_ms=latency_ms,
        model=settings.gemini_model,
    )


def _inline_image_part(image_bytes: bytes) -> Any:
    """Build an inline-data Part from raw image bytes."""
    if not gtypes:
        return image_bytes
    return gtypes.Part.from_bytes(data=image_bytes, mime_type="image/png")


def _safe_json(text: str) -> Optional[Any]:
    try:
        return json.loads(text)
    except Exception:
        # Try to extract first JSON object
        try:
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(text[start:end])
        except Exception:
            return None
    return None


def _offline_fallback(prompt: str) -> str:
    """Return a minimal valid JSON when LLM is unavailable. Used for dev/tests."""
    if "investment thesis" in prompt.lower() or "executive summary" in prompt.lower():
        return json.dumps({
            "executive_summary": "Property is a candidate for retail redevelopment based on road classification and parcel size.",
            "investment_thesis": "Strong visibility with underutilized land supports a long-hold retail pad development.",
            "pros": ["Visible from arterial road", "Adequate parcel size"],
            "cons": ["Zoning may require variance", "Mock data confidence"],
            "redevelopment_potential": "Medium",
            "risk_assessment": "Low-Medium (mock-mode: real zoning not verified)",
            "comparables": ["Mock comp A", "Mock comp B"],
            "acquisition_score": 72,
            "confidence": 0.55,
            "rationale": "Offline stub score.",
        })
    if "email" in prompt.lower() and "draft" in prompt.lower():
        return json.dumps({
            "subject": "Interest in your property at {address}",
            "body": (
                "Hello {owner_name},\n\nI came across your property at {address} and "
                "was impressed by its visibility from {road}. We are actively acquiring "
                "sites in this corridor and would love to discuss.\n\nBest regards,\nAcquisitions Team"
            ),
        })
    if "owner" in prompt.lower():
        return json.dumps({
            "owner_name": "Mock Owner",
            "entity_name": "Sample Holdings LLC",
            "registered_agent": "J. Sample",
            "mailing_address": "123 Mock St, Tempe, AZ 85281",
            "email": "owner@example.com",
            "phone": "(555) 555-5555",
            "confidence": 0.65,
            "simulated": True,
        })
    return json.dumps({"note": "offline-stub", "result": {}})
