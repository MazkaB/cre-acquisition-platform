# Design Spec — AI Multi-Agent Commercial Real Estate Acquisition Platform (v1, Local-First)

**Date:** 2026-07-19
**Status:** Approved for implementation
**Scope:** Phase-1 MVP, fully local. No paid third-party APIs required at runtime except Google Gemini LLM.

---

## 1. Decisions (locked)

| Decision | Choice |
|---|---|
| Scope | Full PRD (14 agents) |
| Database | PostgreSQL 16 + PostGIS via Docker Compose |
| Cache / Queue | Redis 7 via Docker Compose |
| Property data source | OpenStreetMap real fetch (Overpass API) + Gemini synthesis. No ATTOM/CoreLogic. |
| Owner / contact data | Deterministic mock generator (rule-based + LLM) with explicit confidence scores; flagged SIMULATED in UI. |
| Map frontend | Leaflet + OpenStreetMap tiles (no API key) |
| Outreach | Draft generation + HITL Approval Queue + CSV export (email/SMS/direct mail). No live send, no voice. |
| LLM | Google Gemini (single API key) via `google-genai` SDK |
| Orchestration | LangGraph `StateGraph` with 14 agent nodes |
| Backend | FastAPI + Pydantic v2 + SQLAlchemy 2 + GeoAlchemy 2 + APScheduler |
| Frontend | Next.js 14 App Router + TypeScript + Tailwind CSS + Leaflet + TanStack Query |

---

## 2. Repository Layout (monorepo)

```
/
├── docker-compose.yml                 # postgres+postgis, redis
├── .env.example
├── README.md
├── docs/                              # specs, api, architecture
│   └── superpowers/specs/
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py                     # FastAPI entry
│   │   ├── config.py                   # settings (pydantic-settings)
│   │   ├── db/
│   │   │   ├── base.py                 # SQLAlchemy base
│   │   │   ├── session.py              # session + engine
│   │   │   └── models/                 # ORM models
│   │   │       ├── property.py
│   │   │       ├── owner.py
│   │   │       ├── score.py
│   │   │       ├── outreach.py
│   │   │       ├── call.py
│   │   │       ├── campaign.py
│   │   │       ├── agent_run.py
│   │   │       └── user.py
│   │   ├── schemas/                    # Pydantic I/O per agent
│   │   │   ├── common.py
│   │   │   ├── property.py
│   │   │   ├── owner.py
│   │   │   ├── outreach.py
│   │   │   └── ...
│   │   ├── agents/                     # 14 LangGraph agent nodes
│   │   │   ├── state.py                # shared AgentState (TypedDict)
│   │   │   ├── graph.py                # StateGraph wiring
│   │   │   ├── llm.py                  # Gemini client wrapper
│   │   │   ├── ceo.py
│   │   │   ├── search.py
│   │   │   ├── gis.py
│   │   │   ├── satellite.py
│   │   │   ├── traffic.py
│   │   │   ├── zoning.py
│   │   │   ├── scoring.py
│   │   │   ├── owner_intel.py
│   │   │   ├── contact_enrichment.py
│   │   │   ├── email_personalization.py
│   │   │   ├── campaign.py
│   │   │   ├── voice.py                # draft only
│   │   │   ├── crm.py
│   │   │   └── reporting.py
│   │   ├── services/                   # business services (non-agent)
│   │   │   ├── osm.py                  # Overpass client
│   │   │   ├── geo.py                  # PostGIS helpers
│   │   │   ├── owner_mock.py           # rule-based mock owner generator
│   │   │   ├── csv_export.py
│   │   │   └── scheduler.py            # APScheduler (CEO loop)
│   │   ├── api/
│   │   │   ├── properties.py
│   │   │   ├── owners.py
│   │   │   ├── outreach.py
│   │   │   ├── campaigns.py
│   │   │   ├── crm.py
│   │   │   ├── agents.py               # trigger/inspect agent runs
│   │   │   ├── reports.py
│   │   │   ├── maps.py                 # tile proxy / wms
│   │   │   └── auth.py                 # local-only auth (dev token)
│   │   └── utils/
│   │       └── logging.py
│   └── tests/
├── frontend/
│   ├── package.json
│   ├── next.config.mjs
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx                    # Executive dashboard
│   │   ├── map/page.tsx
│   │   ├── properties/page.tsx
│   │   ├── properties/[id]/page.tsx
│   │   ├── ranking/page.tsx
│   │   ├── outreach/page.tsx
│   │   ├── outreach/approvals/page.tsx
│   │   ├── campaigns/page.tsx
│   │   ├── crm/page.tsx
│   │   ├── agents/page.tsx
│   │   ├── reports/page.tsx
│   │   └── login/page.tsx
│   ├── components/
│   │   ├── layout/ (Sidebar, Topbar)
│   │   ├── map/ (MapView, HeatmapLayer, ParcelLayer)
│   │   ├── properties/ (PropertyTable, PropertyDetail, InsightCard)
│   │   ├── outreach/ (ApprovalQueueTable, EmailDraftCard, CampaignTimeline)
│   │   ├── crm/ (PipelineKanban, ActivityTimeline)
│   │   ├── agents/ (AgentRunList, AgentRunDetail)
│   │   └── ui/ (Button, Card, Badge, Modal, etc.)
│   └── lib/ (api client, types, hooks)
└── scripts/
    ├── seed_osm.py                     # fetch OSM for 1 county + seed DB
    ├── seed_demo.py                    # demo seed (cached OSM + mock)
    └── run_pipeline.py                 # CLI to run pipeline once
```

---

## 3. Database Schema (PostGIS-enabled)

All tables use UUID PKs, `created_at`, `updated_at`. Geometry uses SRID 4326.

**properties**
- id (UUID PK), parcel_id (TEXT unique), source (TEXT default 'osm')
- address (TEXT), city, state, county, zip
- geom (geometry(Point,4326)) — GIST index
- parcel_geom (geometry(Polygon,4326)) nullable
- acreage_m2 (FLOAT), acreage (FLOAT) — computed
- zoning_code (TEXT), zoning_raw_text (TEXT)
- road_class (TEXT) — from OSM highway tag
- is_corner (BOOL), is_signalized (BOOL)
- landuse (TEXT) — OSM landuse tag
- status (TEXT) — lifecycle: discovered|analyzing|qualified|contacted|interested|negotiating|under_contract|closed
- created_at, updated_at

**property_scores**
- id, property_id (FK), scoring_run_id (FK)
- traffic_score (0-100), visibility_score, accessibility_score, corner_value_score
- population_score, income_score, competition_score, development_score
- acquisition_score (0-100) — composite
- confidence (0-1)
- evidence (JSONB) — {snippet, source, link}
- model_version (TEXT), scored_at (TZ)

**owners**
- id, property_id (FK)
- owner_name, entity_name (LLC), registered_agent
- mailing_address, email, phone
- source (TEXT: 'mock'|'osm'|'real')
- confidence (0-1), simulated (BOOL)
- linkedin, website, business_size, portfolio_notes (JSONB)
- dnc_listed (BOOL) — compliance flag
- created_at

**outreach**
- id, property_id (FK), owner_id (FK), campaign_id (FK nullable)
- channel (email|sms|direct_mail)
- subject, body (TEXT)
- status (draft|pending_approval|approved|exported|rejected)
- sequence_day (INT), sequence_index (INT)
- approved_by, approved_at
- export_batch_id nullable
- created_at

**campaigns**
- id, name, description, target_filter (JSONB), status
- sequence (JSONB) — [{day:1, template:'initial'}, {day:5,...}]
- created_at

**calls**
- id, property_id, owner_id
- transcript (TEXT), summary, disposition
- simulated (BOOL default true)
- created_at

**agent_runs**
- id, agent_name, input (JSONB), output (JSONB)
- status (running|success|failed), error (TEXT)
- llm_tokens_in, llm_tokens_out, cost_usd (FLOAT)
- latency_ms (INT), started_at, ended_at

**users**
- id, email, password_hash, role (admin|analyst|manager), created_at

**audit_logs**
- id, user_id, action, target_type, target_id, payload (JSONB), created_at

---

## 4. Agent Specifications (14 nodes)

Shared `AgentState` (TypedDict):

```python
class AgentState(TypedDict):
    property_id: Optional[UUID]
    area_filter: Optional[dict]        # bbox / polygon for Search
    raw_features: Optional[dict]       # OSM result cache
    gis: Optional[GisResult]
    satellite: Optional[SatelliteResult]
    traffic: Optional[TrafficResult]
    zoning: Optional[ZoningResult]
    scoring: Optional[ScoringResult]
    owner: Optional[OwnerResult]
    enrichment: Optional[EnrichmentResult]
    email_drafts: Optional[list[EmailDraft]]
    campaign_plan: Optional[CampaignPlan]
    voice_script: Optional[str]
    crm_updates: Optional[list[dict]]
    errors: list[str]
    trace: list[dict]                  # ordered agent call log
```

Each agent:
1. Receives state slice via Pydantic schema
2. Calls Gemini (`gemini-2.0-flash`) for reasoning via `agents/llm.py` with structured JSON output
3. Persists results to DB and writes an `agent_runs` row
4. Returns updated state slice

| # | Agent | Input | Output | LLM use |
|---|---|---|---|---|
| 1 | CEO | playbook config, KPIs | task assignments, daily objectives | Yes (planning) |
| 2 | Search | area_filter (bbox/county) | list of candidate property stubs | No (pure OSM Overpass) |
| 3 | GIS Intelligence | property + parcel_geom | accessibility_score, is_corner | Yes (geo reasoning) |
| 4 | Satellite Vision | property + tile URL | development_score, evidence image | Yes (Gemini Vision on static OSM tile PNG) |
| 5 | Traffic | road_class, intersections | traffic_score, AADT estimate | Yes (calibrate heuristic) |
| 6 | Zoning | zoning_raw_text | allowed_uses, FAR, setbacks | Yes (LLM extraction) |
| 7 | Scoring | all upstream scores | acquisition_score + breakdown | Yes (weighted synthesis) |
| 8 | Owner Intelligence | property | owner record + confidence | Yes (mock generator narrative) |
| 9 | Contact Enrichment | owner | enrichment JSONB | Yes |
| 10 | Email Personalization | owner+property+thesis | email drafts (per campaign step) | Yes |
| 11 | Campaign | approved emails | sequence assignments | Yes (planning) |
| 12 | Voice | owner+property | call script + simulated transcript | Yes (draft only) |
| 13 | CRM | status events | lifecycle transitions, activity log | Yes (summarize) |
| 14 | Reporting | daily aggregates | KPI report JSON | Yes (synthesis) |

### Graph topology

```
START
  └─ CEO ─┐
          ├─> Search ──> (parallel) GIS / Satellite / Traffic / Zoning
          │                            │
          │                            └─> Scoring ──> (gate: score >= threshold?)
          │                                              ├─ no  ──> END
          │                                              └─ yes ──> Owner Intel
          │                                                            │
          │                                                            └─> Contact Enrichment
          │                                                                    │
          │                                                                    └─> Email Personalization
          │                                                                            │
          │                                                                            └─> Campaign (pending_approval)
          │                                                                            └─> Voice (draft only)
          │                                                                            └─> CRM (status=contacted)
          └─> Reporting (final) ──> END
```

Implemented with LangGraph conditional edges; parallel branches via fan-out.

---

## 5. Backend API Surface (REST)

All under `/api/v1`. Standard FastAPI routers:

- `POST /properties/search` — Search agent (trigger Overpass fetch)
- `GET /properties` — list with filters (county, state, score range, acreage, status)
- `GET /properties/{id}` — full detail incl. latest scores, owner, AI insights
- `PATCH /properties/{id}/status` — CRM lifecycle transition
- `GET /properties/{id}/insights` — Gemini executive summary (cached)
- `GET /maps/tiles/{z}/{x}/{y}.png` — proxy to OSM tile server (caches locally)
- `GET /maps/heatmap` — GeoJSON of points weighted by score
- `GET /owners`, `/owners/{id}`
- `POST /outreach/personalize` — run email agent for one property
- `GET /outreach/approvals` — pending queue
- `POST /outreach/approvals/{id}/approve|reject`
- `POST /outreach/export` — generate CSV batch (email/sms/direct_mail)
- `GET /campaigns`, `POST /campaigns`
- `GET /crm/pipeline` — Kanban data
- `POST /agents/run/{agent_name}` — manually trigger any agent
- `GET /agents/runs` — agent_runs list (live monitoring)
- `GET /agents/runs/{id}` — full trace incl. input/output JSON
- `GET /reports/daily` — daily KPI report
- `POST /auth/login` — local-only (dev token, single admin seeded)

---

## 6. Frontend Pages

| Route | Module |
|---|---|
| `/` | Executive dashboard: KPI cards, top opportunities, pipeline value, mini map |
| `/map` | Full Leaflet map: heatmap, parcel pins, layers (zoning, traffic, satellite), filters |
| `/properties` | Sortable/filterable table; click row → detail |
| `/properties/[id]` | Tabs: Overview, AI Insights, Scores breakdown, Owner, Outreach, Activity timeline |
| `/ranking` | AI Opportunity Ranking (sorted by acquisition_score) |
| `/outreach` | Campaign manager + sequence builder |
| `/outreach/approvals` | HITL Approval Queue table (approve/reject/edit draft) |
| `/campaigns` | List + create campaign |
| `/crm` | Pipeline Kanban (drag-and-drop status), activity timeline |
| `/agents` | Agent Monitoring Console: list of runs, latency, tokens, cost, full JSON trace |
| `/reports` | Daily report, exportable |

---

## 7. Data Pipeline (local-first specifics)

**Seed sources:**
1. `scripts/seed_osm.py` — fetches OSM buildings, landuse, highways for a chosen bounding box (default: Tempe, AZ — small enough for fast fetch, real street geometry).
2. `scripts/seed_demo.py` — same as above but uses cached GeoJSON from `scripts/data/sample_tempe.geojson` so it works offline.

**Mock data (clearly marked `simulated=true`):**
- Owners: rule-based generator produces realistic LLC names, registered agents, addresses, emails, phones from public-list-like patterns. Confidence 0.6-0.95.
- AADT estimates: derived from road_class (motorway≈80k, trunk≈40k, primary≈25k, secondary≈12k, residential≈3k) — calibrated by Gemini.
- DNC flag: randomly set ~30% as DNC-listed; outreach agent refuses DNC-listed phone numbers (compliance demonstration).

**Compliance guardrails built-in (per PRD critique):**
- DNC check before any voice/SMS draft
- Unsubscribe placeholder token in every email template
- Audit log entry on every approval/export
- `simulated=true` flag visibly displayed in UI for owners, AADT, calls

---

## 8. LLM Configuration

- Single env var: `GEMINI_API_KEY`
- Default model: `gemini-2.0-flash` (fast, cheap, vision-capable)
- All agents use `google-genai` Python SDK with structured-JSON response schema
- Per-call token usage persisted to `agent_runs`
- Rate limit + retry with exponential backoff (3 retries)

---

## 9. Observability

- Agent runs table serves as execution trace (LangSmith-like, but local)
- Frontend Agent Monitoring Console renders the trace JSON with collapsible input/output per agent
- Backend logs structured JSON to stdout

---

## 10. Local-Run Workflow

```bash
# 1. Copy env
cp .env.example .env  # then fill GEMINI_API_KEY

# 2. Start infra
docker compose up -d   # postgres+postgis, redis

# 3. Backend
cd backend && pip install -e .[dev]
alembic upgrade head
python ../scripts/seed_demo.py
uvicorn app.main:app --reload --port 8000

# 4. Frontend
cd frontend && npm install && npm run dev

# 5. Open http://localhost:3000
```

---

## 11. Manual Prerequisites for the User

1. **Docker Desktop** installed and running (Windows). Required for `docker compose up` (Postgres+PostGIS, Redis).
2. **Python 3.11+** installed.
3. **Node.js 20 LTS** installed.
4. **(Already provided)** `GEMINI_API_KEY` — will be embedded in `.env`.

No other paid API keys required.

---

## 12. Out of Scope for v1 (deferred)

- Real ATTOM / CoreLogic / Regid parcel data
- Real Twilio voice calls / SendGrid email send
- ElevenLabs / LiveKit realtime voice
- SSO / OAuth (only local dev auth)
- Multi-tenant row-level security
- Drone imagery, Maxar/Planet satellite
- Production deployment (Terraform, Kubernetes)

These are stubbed with mock/simulated data clearly labeled.

---

## 13. Success Criteria for v1

- `docker compose up` starts Postgres+PostGIS+Redis cleanly
- Backend serves OpenAPI docs at `/docs` and all routers respond
- Seeding fetches real OSM data for Tempe, AZ bbox
- All 14 agents can be triggered via API and produce persisted output
- HITL Approval Queue works end-to-end (draft → approve → export CSV)
- Frontend loads all 10 dashboard modules with real data from backend
- Agent Monitoring Console shows traceable runs with token usage
- One CLI command (`scripts/run_pipeline.py`) runs the full pipeline end-to-end on a sample area
