# Contributing

Thanks for your interest in improving the CRE Acquisition Platform! This is an open-source project — PRs welcome.

## Project layout

```
backend/      FastAPI + LangGraph + SQLAlchemy 2 + PostGIS
  app/agents/         14 LangGraph agent nodes (one file each)
  app/api/            FastAPI routers (one file per domain)
  app/db/models/      SQLAlchemy ORM models
  app/services/       Business logic (OSM, owner_mock, csv_export,
                      settings_service, email_send, scheduler, geo)
  alembic/versions/   DB migrations
frontend/     Next.js 14 App Router + TypeScript + Tailwind + Leaflet
  app/                One directory per route
  components/         Reusable React components
  lib/                api client, types, hooks
scripts/      CLI utilities (seed_demo, seed_osm, seed_test_data, run_pipeline)
docs/         Design specs, BYOK guide, security reports
```

## Local development setup

See `README.md` for the canonical quick-start. Short version:

```bash
# 1. Infra (Postgres+PostGIS+Redis)
docker compose up -d

# 2. Backend
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000

# 3. Frontend
cd ../frontend
npm install
npm run dev
```

For development without Docker, set `DATABASE_URL=sqlite:///./test.db` — the platform auto-falls back to SQLite (geometry/JSON columns use cross-dialect custom types).

## Where to add new features

### Adding a new agent

1. Create `backend/app/agents/my_agent.py`:
   ```python
   from app.agents.agent_base import run_agent
   
   def _my_prompt(state, db):
       return "You are ... Return JSON: {...}"
   
   @run_agent("my_agent", schema={...})
   def my_agent(state, db, *, llm_text, llm_parsed):
       # 1. Read from state
       prop = db.get(Property, ...)
       # 2. Use llm_parsed (Gemini JSON output)
       data = llm_parsed or {}
       # 3. Persist side effects
       db.add(SomeRow(...))
       # 4. Return output dict (NOT the whole state — see agent_base.py)
       return {"my_output": data}
   
   my_agent._prompt = _my_prompt
   ```

2. Wire it into `backend/app/agents/graph.py:build_graph()`:
   ```python
   builder.add_node("my_agent_node", _bind(_my_node))
   builder.add_edge("upstream_node", "my_agent_node")
   builder.add_edge("my_agent_node", "downstream_node")
   ```

3. Add the new state key to `backend/app/agents/state.py:AgentState` if it persists state.

### Adding a new API endpoint

1. Pick the right router in `backend/app/api/` (or create a new one + register in `main.py`).
2. Use the `DbDep` and `AuthDep` dependencies.
3. Add a Pydantic schema in `backend/app/schemas/`.
4. Write a test (see below).

### Adding a new BYOK integration

The BYOK foundation is `backend/app/services/settings_service.py`. Each integration reads its config via a typed accessor:

- `llm_config(db)` → `{provider, model, gemini_api_key, vertex_project, ...}`
- `email_config(db)` → `{provider, smtp_host, smtp_password, ...}`
- `parcel_config(db)` → `{provider, regrid_api_key, attom_api_key, ...}`
- `voice_config(db)` → `{enabled, twilio_account_sid, ...}`
- `scoring_config(db)` → `{weights, threshold}`

To add a new provider (e.g. SendGrid for email):

1. Add settings keys to `DEFAULT_SETTINGS` in `backend/app/db/models/settings.py`.
2. Add a new accessor in `settings_service.py` (e.g. `sendgrid_config(db)`).
3. Implement the adapter in `backend/app/services/email_sendgrid.py`.
4. Update the relevant service to dispatch based on `provider`.

### Adding a new frontend page

1. Create `frontend/app/your-route/page.tsx` (App Router).
2. Use `'use client'` at the top for pages that fetch data.
3. Use `apiFetch` from `@/lib/api` and TanStack Query hooks.
4. Add a Sidebar entry in `frontend/components/layout/Sidebar.tsx`.
5. Add types to `frontend/lib/types.ts`.

## Coding conventions

- **Python**: `from __future__ import annotations`, type hints everywhere, `structlog` for logging, single-quoted strings, 4-space indent, 110-char line length (ruff default).
- **TypeScript**: strict-ish (we use `strict: false` for ergonomics but type everything anyway), single quotes, 2-space indent, named exports.
- **Naming**: snake_case in Python, camelCase in TS, kebab-case in URLs, PascalCase for React components and Python classes.
- **No hardcoded secrets** in any file. Use the Settings service or `.env`.
- **All agent calls** go through `run_agent` decorator — never call LLM directly bypassing the trace/log layer.

## Testing

There's currently no automated test suite. Before submitting a PR:

1. Manually run the full pipeline on one property via UI (click "Run Full Pipeline") — confirm all 12 visible agents succeed in Agent Console.
2. Verify your change doesn't break TypeScript: `cd frontend && npx tsc --noEmit`.
3. Verify your change doesn't break Python imports: `cd backend && python -c "import app.main"`.
4. If you added a new endpoint, smoke-test via curl or the `/docs` Swagger UI.

A `pytest` suite is a welcome contribution. See "Gap G1-G9" in `docs/E2E-SECURITY-IMPROVEMENT-REPORT.md`.

## Submitting changes

1. Fork the repo, create a feature branch (`git checkout -b feat/my-feature`).
2. Commit with a clear message (`feat: add polygon search`, `fix: token tracking in parallel branches`, etc.).
3. Open a PR with: description of the change, screenshots if UI, and confirmation that you ran the manual smoke tests above.

## Roadmap

See `docs/E2E-SECURITY-IMPROVEMENT-REPORT.md` §4 (Improvement Analysis) for the prioritized v2 roadmap. Top items where help is most needed:

- **Tests** — pytest unit + integration suite, Playwright E2E specs
- **Real parcel adapters** — Regrid, ATTOM implementations
- **Real voice pipeline** — Twilio + ElevenLabs + LiveKit
- **Multi-tenant RLS** — Postgres row-level security per organization
- **CI/CD** — GitHub Actions: lint, test, build, migrate gate

## License

MIT (see `LICENSE`). By contributing you agree your contributions are licensed MIT.
