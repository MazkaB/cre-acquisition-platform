# 🏢 AI Multi-Agent Commercial Real Estate Acquisition Platform

> Open-source, self-hosted, multi-agent platform that automates commercial real estate acquisition: discover parcels → score opportunities → enrich owners → draft outreach → manage the deal pipeline.

**Bring Your Own Key.** Works out-of-the-box with zero API keys (offline demo mode), then unlock real LLM / live email / parcel data by plugging your own keys into the Settings UI.

---

## ✨ What it does

A single platform replaces 6+ disconnected tools (GIS, list brokers, skip-trace, ESP, CRM, spreadsheets). 14 specialized AI agents orchestrated by LangGraph run the full acquisition workflow 24/7:

```
       CEO Agent (planning + KPIs)
              │
       Search Agent (OpenStreetMap Overpass)
              │
   ┌──────────┴──────────┐
   GIS     Satellite     Traffic    Zoning      (parallel analysis)
   │          │            │          │
   └──────────┴──── score gate ───────┘
                     │
              Scoring Agent (0-100 composite)
                     │
              Owner Intel + Contact Enrichment
                     │
              Email Personalization + Campaign
                     │
              Voice + CRM + Reporting
```

Every agent call is traced with input/output JSON, latency, token count, and cost — like having a local LangSmith.

---

## 🚀 Quick start (5 minutes, zero API keys)

```bash
git clone https://github.com/MazkaB/cre-acquisition-platform.git
cd cre-acquisition-platform

# 1. Infra (Postgres+PostGIS+Redis via Docker)
docker compose up -d

# 2. Configure (defaults work for offline demo)
cp .env.example .env

# 3. Backend
cd backend
pip install -r requirements.txt
alembic upgrade head
python ../scripts/seed_demo.py    # 30 demo properties in Tempe, AZ
uvicorn app.main:app --reload --port 8000

# 4. Frontend (separate terminal)
cd ../frontend
npm install
npm run dev

# 5. Open http://localhost:3000
```

This gets you a fully working demo with synthetic data and offline AI stubs. To enable real AI analysis, follow [BYOK.md](docs/BYOK.md).

---

## 🔌 Bring Your Own Key (BYOK)

Edit `/settings` in the UI. Everything is pluggable:

| Integration | Default | Provider options |
|---|---|---|
| **LLM** | offline stub | **Vertex AI** (ADC, recommended) · **Gemini Developer API** · OpenAI (soon) · Anthropic (soon) |
| **Parcel data** | OpenStreetMap (free) | **Regrid** · **ATTOM** (paid, real owner+APN+tax) |
| **Email** | CSV export | **SMTP** (live send with any provider: Gmail, SendGrid, Mailgun…) |
| **SMS / Voice** | drafts only | **Twilio** (SMS first; live AI voice is a Phase 2 goal) |
| **Scoring weights** | balanced | **One-click presets**: Retail Pad · QSR · Industrial · Multifamily |

See **[docs/BYOK.md](docs/BYOK.md)** for setup details and key-rotation guidance.

---

## 📸 Screenshots

### Executive Dashboard — live KPIs, top opportunities, agent activity
![Dashboard](e2e-screenshots/dashboard.png)

### Interactive Map — Leaflet + OpenStreetMap, color-coded by acquisition score
![Map](e2e-screenshots/map.png)

### Property Detail — AI Insights from real LLM + scores breakdown
![Property Detail](e2e-screenshots/property-detail.png)

### Agent Console — every LangGraph run traced with tokens + cost
![Agent Console](e2e-screenshots/agent-console.png)

### CRM Pipeline — 8-stage Kanban + Vertex-AI-generated narrative
![CRM](e2e-screenshots/crm.png)

### BYOK Settings — edit LLM/email/parcel/scoring config without touching env files
![Settings](e2e-screenshots/settings.png)

### Property Comparison — side-by-side score bars for 2-4 properties
![Compare](e2e-screenshots/compare.png)

### Activity Feed — global audit timeline
![Activity](e2e-screenshots/activity.png)

### Bulk Actions — select N properties, compare or favorite in one click
![Bulk Actions](e2e-screenshots/bulk-actions.png)

---

## 🧱 Architecture

```
.
├── backend/                  FastAPI + LangGraph + SQLAlchemy 2 + PostGIS
│   ├── app/agents/           14 LangGraph agent nodes (one file each)
│   ├── app/api/              FastAPI routers (16 routers, 48+ routes)
│   ├── app/db/models/        SQLAlchemy ORM (14 tables)
│   ├── app/services/         Business logic (OSM, BYOK, SMTP, csv_export, …)
│   └── alembic/versions/     DB migrations
├── frontend/                 Next.js 14 App Router + TypeScript + Tailwind + Leaflet
│   ├── app/                  15 routes
│   ├── components/           UI primitives + Leaflet map
│   └── lib/                  api client, types
├── scripts/                  CLI: seed_demo, seed_osm, seed_test_data, run_pipeline
├── docs/                     Design spec, BYOK guide, security report
├── docker-compose.yml        Postgres+PostGIS+Redis
└── .env.example              Configuration template
```

### Tech stack

| Layer | Choice | Why |
|---|---|---|
| **Frontend** | Next.js 14 + TypeScript + Tailwind + Leaflet | Mainstream, well-tooled, no vendor lock-in |
| **Backend** | FastAPI + Pydantic v2 + SQLAlchemy 2 | Async-capable, type-safe, OpenAPI built-in |
| **Orchestration** | LangGraph `StateGraph` | Parallel branches, conditional edges, builtin retry semantics |
| **Database** | PostgreSQL 16 + PostGIS 3.4 | Spatial indexes (GIST), true geometry queries |
| **Cache / Queue** | Redis 7 | Tile cache, future Celery broker |
| **LLM** | Google Vertex AI (Gemini 2.5 Flash/Pro) | Multi-modal, fast, cheap, structured JSON output |
| **Map data** | OpenStreetMap Overpass (free, no key) | Works globally, no vendor lock-in |

### Why this matters

- **No vendor lock-in.** Every external integration is behind a BYOK config — LLM, parcel data, email, voice. Swap any provider from the UI.
- **Real AI tracing.** Every agent call writes a row to `agent_runs` with full input/output JSON, latency, token count, USD cost. The Agent Console UI renders this in real-time.
- **Graceful degradation.** No LLM key? Offline stubs produce deterministic JSON. No Docker? SQLite mode works (PostGIS functions have Python fallbacks). No internet? Overpass has 3-endpoint fallback + synthetic generator.
- **Compliance built-in.** DNC flag on owners (TCPA), unsubscribe token in every email template (CAN-SPAM), audit log on every state change, fail-closed startup guard refusing default secrets in non-dev environments.

---

## 🤖 The 14 agents

| # | Agent | Responsibility |
|---|---|---|
| 1 | **CEO** | Daily objectives, KPI snapshot, task delegation |
| 2 | **Search** | OpenStreetMap Overpass candidate discovery |
| 3 | **GIS Intelligence** | Accessibility + corner-lot scoring |
| 4 | **Satellite Vision** | Gemini Vision analysis of map tiles (with heuristic fallback) |
| 5 | **Traffic Intelligence** | AADT estimate from road class |
| 6 | **Zoning Intelligence** | LLM extraction of allowed uses / FAR / setbacks |
| 7 | **Property Scoring** | Weighted composite acquisition_score (0–100) — weights user-configurable |
| 8 | **Owner Intelligence** | Owner discovery (mock by default; swap real adapter via BYOK) |
| 9 | **Contact Enrichment** | LinkedIn / website / portfolio |
| 10 | **Email Personalization** | Concise, property-specific drafts |
| 11 | **Campaign** | Multi-step email sequences (Day 1/5/12/20) |
| 12 | **Voice** | Qualification call script + simulated transcript (DNC-aware) |
| 13 | **CRM** | Lifecycle transitions (discovered → … → closed) + audit log |
| 14 | **Reporting** | Daily KPI narrative (5-min cached to avoid LLM burn) |

---

## 🎯 Dashboard modules

15 routes covering the full lifecycle:

| Route | Module |
|---|---|
| `/` | Executive Dashboard — KPI cards, top opportunities, recent agent activity, pipeline snapshot |
| `/map` | Interactive Map — Leaflet + OSM, color-coded by score |
| `/properties` | Property Explorer — filter, sort, **bulk select** |
| `/properties/[id]` | Property Detail — Overview, AI Insights, Scores, Owner, **★ Favorite**, **Notes & Tasks** |
| `/ranking` | AI Ranking — sorted by acquisition_score |
| `/compare` | **Property Comparison** — side-by-side 2-4 properties with best-value highlighting |
| `/outreach` | Campaign Manager |
| `/outreach/approvals` | HITL Approval Queue — approve/reject/edit, **SMTP Send** button when configured |
| `/campaigns` | Campaigns CRUD |
| `/crm` | CRM Kanban — 8 stages, drag-friendly cards, activity timeline |
| `/activity` | **Global Activity Feed** — audit log timeline with filters |
| `/agents` | Agent Console — every LangGraph run with latency, tokens, cost, full JSON trace |
| `/reports` | Daily report |
| `/settings` | **BYOK Settings** — LLM, parcel, email, voice, scoring config |

---

## 🔌 API surface

48+ REST endpoints under `/api/v1`. Highlights:

- `POST /properties/{id}/run-pipeline` — run the full 14-agent pipeline
- `POST /agents/run/discovery` — Overpass search by bbox
- `GET /maps/heatmap` — GeoJSON weighted by score
- `GET /reports/daily` — KPI snapshot
- `GET/PUT/POST /settings[/bulk]` — BYOK config
- `GET /compare?ids=...` — side-by-side comparison
- `POST /properties/{id}/notes` — notes & tasks
- `POST /favorites/{id}` — toggle watchlist
- `POST /outreach/{id}/send` — SMTP send (BYOK)
- `GET /agents/runs/{id}` — full agent trace (input/output JSON)

Swagger UI at http://localhost:8000/docs.

---

## 🛠 Development

### Without Docker (SQLite test mode)

The platform auto-detects SQLite via `DATABASE_URL=sqlite:///./test.db`. Geometry/JSON/UUID columns use cross-dialect custom types so the entire stack runs without Postgres+PostGIS — great for unit tests and quick iteration.

```bash
DATABASE_URL=sqlite:///./test.db python scripts/seed_test_data.py
DATABASE_URL=sqlite:///./test.db uvicorn app.main:app --reload
```

### CLI

```bash
# Fetch real OSM data for any bbox
python scripts/seed_osm.py --bbox -122.5,37.7,-122.4,37.8  # San Francisco

# Run the full pipeline on N properties
python scripts/run_pipeline.py --all --limit 10

# Run on a single property
python scripts/run_pipeline.py --property <UUID>
```

### Cost observed in production testing

End-to-end pipeline of 12 LLM-backed agents (real Vertex AI `gemini-2.5-flash`): **~$0.009 per run**, 71 seconds, ~4,800 tokens. Full test session with 59 LLM runs: **$0.10 total**.

---

## 🛡 Security & compliance

- **Auth gating**: explicit `AUTH_DISABLED=true` required to skip auth (default fail-closed); startup refuses non-dev environments with default secrets
- **Security headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Content-Security-Policy`, `Referrer-Policy`, `Permissions-Policy`, HSTS in non-dev
- **Rate limiting**: `slowapi` global 1000/hour/IP default + per-route limits on LLM endpoints
- **Secrets**: never echoed by `/auth/login`; constant-time compare; masked in API responses (`?unmask=true` to override); `.env` gitignored
- **Tile proxy**: validates `0 ≤ x,y < 2^z` (prevents abuse)
- **Enum validation**: lifecycle status + outreach status use Pydantic `Literal` (HTTP 422 on invalid)
- **DNC compliance**: owners carry `dnc_listed` flag; voice & email agents skip DNC numbers
- **CAN-SPAM**: every email template has `List-Unsubscribe` header + STOP footer
- **Audit trail**: `audit_logs` table records every state change, export, and email send

Full security audit: [docs/E2E-SECURITY-IMPROVEMENT-REPORT.md](docs/E2E-SECURITY-IMPROVEMENT-REPORT.md).

---

## 🗺 Roadmap

What's **done** (v1):
- ✅ 14 agents + LangGraph orchestration
- ✅ BYOK Settings UI + service
- ✅ Real Vertex AI integration (verified end-to-end)
- ✅ Property notes/tasks + favorites + comparison + saved searches
- ✅ Bulk actions + activity feed
- ✅ SMTP email send (BYOK)
- ✅ Custom scoring weights + presets
- ✅ PostGIS + SQLite fallback
- ✅ 15 frontend modules

What's **next** (v2 — contributions welcome, see [CONTRIBUTING.md](CONTRIBUTING.md)):
- 🚧 OpenAI + Anthropic LLM providers (keys already in settings schema, adapters TODO)
- 🚧 Regrid + ATTOM parcel adapters (interface ready, implementations TODO)
- 🚧 Polygon/radius search on map
- 🚧 Real Twilio SMS send
- 🚧 Real satellite imagery (Maxar/Planet)
- 🚧 Multi-tenant row-level security
- 🚧 OAuth + multi-user
- 🚧 KPI timeseries charts
- 🚧 Test suite (pytest + Playwright)
- 🚧 CI/CD + Dockerfiles + Terraform

---

## 🤝 Contributing

PRs welcome! See [CONTRIBUTING.md](CONTRIBUTING.md).

Top needs:
1. Tests — pytest unit + integration, Playwright E2E specs
2. Real parcel adapters — Regrid, ATTOM
3. Real voice pipeline — Twilio + ElevenLabs
4. Multi-tenant RLS — Postgres row-level security
5. CI/CD — GitHub Actions

---

## 📄 License

MIT — see [LICENSE](LICENSE).

By contributing, you agree your contributions are licensed under the same terms.

---

## 🙏 Acknowledgements

Built with these excellent open-source projects:
- [LangGraph](https://github.com/langchain-ai/langgraph) — agent orchestration
- [FastAPI](https://fastapi.tiangolo.com/) — Python API framework
- [Next.js](https://nextjs.org/) — React framework
- [PostGIS](https://postgis.net/) — spatial database extension
- [Leaflet](https://leafletjs.com/) — mapping library
- [OpenStreetMap](https://www.openstreetmap.org/) — free geographic data
- [Google Vertex AI / Gemini](https://cloud.google.com/vertex-ai) — multi-modal LLMs

---

## ⚠️ Disclaimer

This software is provided as-is for educational and research purposes. Commercial real estate outreach in the United States is regulated by **TCPA** (telephone), **CAN-SPAM** (email), the **Fair Housing Act** (anti-discrimination in scoring using demographic data), and **state real-estate licensing laws**. The platform includes guardrails (DNC scrubbing, unsubscribe tokens, audit trails) but **you are responsible** for compliance with all applicable laws before deploying. Consult an attorney.
