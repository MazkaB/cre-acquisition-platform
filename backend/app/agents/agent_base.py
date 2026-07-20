"""Base helper for all 14 agents.

Provides `run_agent()` decorator + DB logging to `agent_runs`. Each agent:
1. Accepts AgentState + DB session (a short-lived one is created internally
   if not provided, to keep LangGraph parallel nodes thread-safe).
2. Builds prompt from state.
3. Calls LLM.
4. Persists to appropriate tables.
5. Writes `agent_runs` row.
6. Returns updated state slice.

IMPORTANT: LangGraph runs parallel nodes (gis/satellite/traffic/zoning) in
separate threads. SQLAlchemy Sessions are NOT thread-safe. So each agent
invocation creates its own Session via SessionLocal() and closes it.
The caller may still pass a session for backward-compatibility / scripts.
"""
from __future__ import annotations

import functools
import time
import uuid
from datetime import datetime
from typing import Any, Callable, Optional

from sqlalchemy.orm import Session

from app.agents.llm import generate
from app.db.models.agent_run import AgentRun
from app.db.session import SessionLocal
from app.utils.logging import log

# Rough per-1k-token USD costs (model-dependent; conservative)
PRICE_PER_1K_IN = 0.00035
PRICE_PER_1K_OUT = 0.00105


def run_agent(
    agent_name: str,
    *,
    persist: Optional[Callable[[Session, dict, dict[str, Any]], dict]] = None,
    schema: Optional[dict] = None,
    temperature: float = 0.3,
    max_output_tokens: int = 2048,
    use_llm: bool = True,
) -> Callable:
    """Decorator wrapping an agent implementation.

    The wrapped function should have signature:
        fn(state: AgentState, db: Session, *, llm_text: str, llm_parsed: Any) -> dict
    and return the agent's output dict.

    The decorator:
    - builds context from state
    - calls LLM (if use_llm=True) by calling fn with prompt kwarg
    - persists via `persist` callback
    - logs to agent_runs
    """

    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(state: dict, db: Optional[Session] = None) -> dict:
            started = time.time()
            started_dt = datetime.utcnow()
            # Use caller-provided session if given (for scripts/tests), else
            # create a fresh one. This keeps parallel LangGraph nodes isolated.
            owns_session = db is None
            if owns_session:
                db = SessionLocal()

            try:
                return _run_once(state, db, fn, started, started_dt)
            finally:
                if owns_session:
                    db.close()

        def _run_once(state: dict, db: Session, fn: Callable, started: float, started_dt: datetime) -> dict:
            prop_id_str = state.get("property_id")
            prop_id: Optional[uuid.UUID] = None
            if prop_id_str:
                try:
                    prop_id = uuid.UUID(str(prop_id_str))
                except (ValueError, TypeError):
                    prop_id = None

            run = AgentRun(
                agent_name=agent_name,
                property_id=prop_id,
                status="running",
                started_at=started_dt,
            )
            db.add(run)
            db.commit()
            db.refresh(run)

            # Build prompt via a sibling function `_prompt` if exists, else fn must build it.
            # NOTE: `_prompt`/`_images` are attached to `wrapper` (the outer decorated
            # function) by each agent module AFTER decoration. So we must look them up
            # on `wrapper`, not on `fn` (the inner unwrapped function).
            prompt_fn = getattr(wrapper, "_prompt", None) or getattr(fn, "_prompt", None)
            images_fn = getattr(wrapper, "_images", None) or getattr(fn, "_images", None)

            llm_text = ""
            llm_parsed: Any = None
            tokens_in = 0
            tokens_out = 0
            model = "none"

            try:
                if use_llm:
                    prompt = ""
                    images: Optional[list[bytes]] = None
                    if prompt_fn:
                        prompt = prompt_fn(state, db)
                    if images_fn:
                        images = images_fn(state, db)
                    if prompt:
                        resp = generate(
                            prompt,
                            response_schema=schema,
                            images=images,
                            temperature=temperature,
                            max_output_tokens=max_output_tokens,
                        )
                        llm_text = resp.text
                        llm_parsed = resp.parsed
                        tokens_in = resp.tokens_in
                        tokens_out = resp.tokens_out
                        model = resp.model

                output = fn(state, db, llm_text=llm_text, llm_parsed=llm_parsed)
                if output is None:
                    output = {}

                # Persist domain rows
                if persist:
                    persist(db, state, output)

                latency_ms = int((time.time() - started) * 1000)
                run.status = "success"
                run.input = {k: v for k, v in state.items() if k in ("property_id", "bbox", "area_name")}
                run.output = _jsonable(output)
                run.llm_tokens_in = tokens_in
                run.llm_tokens_out = tokens_out
                run.cost_usd = round(
                    (tokens_in * PRICE_PER_1K_IN + tokens_out * PRICE_PER_1K_OUT) / 1000.0, 6
                )
                run.latency_ms = latency_ms
                run.ended_at = datetime.utcnow()
                db.add(run)
                db.commit()

                # IMPORTANT: only return the slice this node owns + reducer
                # contributions. Returning the full state breaks LangGraph's
                # parallel-branch concurrency model (InvalidUpdateError).
                slice_out: dict[str, Any] = {
                    "trace": [{
                        "agent": agent_name,
                        "status": "success",
                        "latency_ms": latency_ms,
                        "tokens_in": tokens_in,
                        "tokens_out": tokens_out,
                        "model": model,
                    }],
                }
                slice_out[agent_name_to_state_key(agent_name)] = output
                # Keep local state in sync for non-LangGraph callers (scripts/tests)
                state.setdefault("trace", []).extend(slice_out["trace"])
                state[agent_name_to_state_key(agent_name)] = output
                log.info(
                    "agent.success",
                    agent=agent_name,
                    property_id=str(prop_id) if prop_id else None,
                    latency_ms=latency_ms,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                )
                return slice_out

            except Exception as exc:
                db.rollback()
                latency_ms = int((time.time() - started) * 1000)
                # Try to mark the run failed in a fresh transaction
                try:
                    failed_run = AgentRun(
                        agent_name=agent_name,
                        property_id=prop_id,
                        status="failed",
                        error=str(exc)[:5000],
                        latency_ms=latency_ms,
                        started_at=started_dt,
                        ended_at=datetime.utcnow(),
                    )
                    db.add(failed_run)
                    db.commit()
                except Exception:
                    db.rollback()
                err_msg = f"{agent_name}: {exc}"
                state.setdefault("errors", []).append(err_msg)
                log.error("agent.failed", agent=agent_name, error=str(exc))
                return {
                    "errors": [err_msg],
                    "trace": [{
                        "agent": agent_name,
                        "status": "failed",
                        "latency_ms": latency_ms,
                        "error": str(exc)[:200],
                    }],
                }

        return wrapper

    return decorator


def agent_name_to_state_key(name: str) -> str:
    """Map agent file/module name to AgentState key."""
    mapping = {
        "ceo": "ceo_objectives",
        "search": "candidates",
        "gis": "gis",
        "satellite": "satellite",
        "traffic": "traffic",
        "zoning": "zoning",
        "scoring": "scoring",
        "owner_intel": "owner",
        "contact_enrichment": "enrichment",
        "email_personalization": "email_drafts",
        "campaign": "campaign_plan",
        "voice": "voice_script",
        "crm": "crm_updates",
        "reporting": "report",
    }
    return mapping.get(name, name)


def _jsonable(obj: Any) -> Any:
    """Best-effort deep conversion to JSON-safe types for storage in JSONB."""
    try:
        import json

        json.dumps(obj, default=str)
        return obj
    except Exception:
        return str(obj)
