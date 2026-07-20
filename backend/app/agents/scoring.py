"""Property Scoring Agent — combines all upstream scores into acquisition_score."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_base import run_agent
from app.db.models.property import Property
from app.db.models.scoring_run import PropertyScore, ScoringRun


_DEFAULT_WEIGHTS = {
    "traffic": 0.20,
    "visibility": 0.10,  # derived from corner/accessibility
    "accessibility": 0.15,
    "corner_value": 0.10,
    "population": 0.10,
    "income": 0.10,
    "competition": 0.05,
    "development": 0.20,
}


def _scoring_prompt(state: dict, db: Session) -> str:
    return f"""You are a Property Scoring Agent. Synthesize an acquisition score (0-100).

Upstream scores from prior agents (already-computed JSON):
- GIS: {state.get('gis', {})}
- Satellite: {state.get('satellite', {})}
- Traffic: {state.get('traffic', {})}
- Zoning: {state.get('zoning', {})}

Produce a weighted synthesis. Respond with strict JSON:
{{
  "acquisition_score": 0-100,
  "traffic_score": 0-100,
  "visibility_score": 0-100,
  "accessibility_score": 0-100,
  "corner_value_score": 0-100,
  "population_score": 0-100,
  "income_score": 0-100,
  "competition_score": 0-100,
  "development_score": 0-100,
  "confidence": 0.0-1.0,
  "rationale": "short paragraph"
}}
"""


@run_agent(
    "scoring",
    schema={
        "type": "object",
        "properties": {
            "acquisition_score": {"type": "number"},
            "traffic_score": {"type": "number"},
            "visibility_score": {"type": "number"},
            "accessibility_score": {"type": "number"},
            "corner_value_score": {"type": "number"},
            "population_score": {"type": "number"},
            "income_score": {"type": "number"},
            "competition_score": {"type": "number"},
            "development_score": {"type": "number"},
            "confidence": {"type": "number"},
            "rationale": {"type": "string"},
        },
        "required": ["acquisition_score", "confidence"],
    },
)
def scoring_agent(state: dict, db: Session, *, llm_text: str, llm_parsed: Any) -> dict:
    prop_id_str = state.get("property_id")
    if not prop_id_str:
        raise ValueError("scoring_agent requires property_id")
    prop = db.get(Property, uuid.UUID(str(prop_id_str)))
    if not prop:
        raise ValueError(f"Property {prop_id_str} not found")

    gis = state.get("gis", {}) or {}
    sat = state.get("satellite", {}) or {}
    traffic = state.get("traffic", {}) or {}
    zoning = state.get("zoning", {}) or {}

    data = llm_parsed or {}

    # Fallback weighted synthesis if LLM didn't return numeric scores
    if not isinstance(data.get("acquisition_score"), (int, float)):
        # BYOK: read weights from settings table (user-configurable).
        # Falls back to _DEFAULT_WEIGHTS if settings unavailable.
        w = _DEFAULT_WEIGHTS
        try:
            from app.services.settings_service import scoring_config
            cfg = scoring_config(db)
            user_weights = cfg.get("weights") or {}
            if isinstance(user_weights, dict) and user_weights:
                # Validate weights — must have all expected keys
                merged = {**_DEFAULT_WEIGHTS, **{k: float(v) for k, v in user_weights.items() if k in _DEFAULT_WEIGHTS}}
                w = merged
        except Exception:
            pass

        traffic_s = traffic.get("traffic_score", 40)
        accessibility = gis.get("accessibility_score", 40)
        corner = gis.get("corner_value_score", 40)
        development = sat.get("development_score", 40)
        visibility = (corner + accessibility) / 2.0
        composite = (
            traffic_s * w["traffic"]
            + visibility * w["visibility"]
            + accessibility * w["accessibility"]
            + corner * w["corner_value"]
            + 60 * w["population"]      # placeholder
            + 60 * w["income"]          # placeholder
            + 50 * w["competition"]     # placeholder
            + development * w["development"]
        )
        data = {
            "acquisition_score": round(composite, 1),
            "traffic_score": traffic_s,
            "visibility_score": round(visibility, 1),
            "accessibility_score": accessibility,
            "corner_value_score": corner,
            "population_score": 60,
            "income_score": 60,
            "competition_score": 50,
            "development_score": development,
            "confidence": 0.55,
            "rationale": "Weighted composite (offline weights applied).",
        }

    # Persist scoring run + score row
    scoring_run = ScoringRun(
        name=f"single-{prop.id}",
        config={"weights": _DEFAULT_WEIGHTS},
        started_at=datetime.utcnow(),
        finished_at=datetime.utcnow(),
        model_version="v1",
    )
    db.add(scoring_run)
    db.flush()

    score_row = PropertyScore(
        property_id=prop.id,
        scoring_run_id=scoring_run.id,
        traffic_score=data.get("traffic_score"),
        visibility_score=data.get("visibility_score"),
        accessibility_score=data.get("accessibility_score"),
        corner_value_score=data.get("corner_value_score"),
        population_score=data.get("population_score"),
        income_score=data.get("income_score"),
        competition_score=data.get("competition_score"),
        development_score=data.get("development_score"),
        acquisition_score=data["acquisition_score"],
        confidence=data.get("confidence", 0.5),
        rationale=data.get("rationale"),
        evidence={
            "gis": gis,
            "satellite": sat,
            "traffic": traffic,
            "zoning": zoning,
        },
        model_version="v1",
        scored_at=datetime.utcnow(),
    )
    db.add(score_row)

    return data


scoring_agent._prompt = _scoring_prompt  # type: ignore[attr-defined]
