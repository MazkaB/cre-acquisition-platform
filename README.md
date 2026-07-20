# AI Multi-Agent Commercial Real Estate Acquisition Platform (v1 — Local)

End-to-end implementation of the Phase-1 PRD: 14 specialized AI agents orchestrated by LangGraph, PostGIS-backed property database, real OpenStreetMap ingestion, HITL outreach approval queue, and 10 dashboard modules.

> **Scope:** Local-first v1. No paid third-party APIs (no ATTOM/CoreLogic/Twilio/Mapbox). Only Google Gemini is used as the LLM (single API key). When unavailable, the system gracefully degrades to deterministic offline stubs so you can still demo everything end-to-end.

---

## ✨ What's included

**Backend (FastAPI + LangGraph + PostGIS)**
- 14 AI agents wired into a LangGraph `StateGraph` with conditional gating (skip outreach if score < threshold):
  1. **CEO** — daily objectives + KPI snapshot
  2. **Search** — Overpass (OpenStreetMap) candidate discovery
  3. **GIS Intelligence** — accessibility + corner-lot scoring
  4. **Satellite Vision** — Gemini Vision on OSM static tiles (with heuristic fallback)
  5. **Traffic Intelligence** — AADT estimate from road class
  6. **Zoning Intelligence** — LLM extraction of allowed uses / FAR / setbacks
  7. **Property Scoring** — weighted composite acquisition_score (0–100)
  8. **Owner Intelligence** — deterministic mock owner generator (clearly `simulated=true`)
  9. **Contact Enrichment** — LinkedIn / website / portfolio (simulated)
  10. **Email Personalization** — concise personalized drafts
  11. **Campaign** — multi-step email sequence (Day 1/5/12/20)
  12. **Voice** — qualification call script + simulated transcript (DNC-aware, no live call)
  13. **CRM** — lifecycle transitions (discovered → … → closed) + audit log
  14. **Reporting** — daily KPI report
- Every agent call persisted to `agent_runs` (latency, tokens, cost, full input/output JSON) — serves as a local LangSmith.
- APScheduler background loop runs CEO + Reporting periodically.
- Compliance built-in: DNC flag on owners, audit log on every approval/export, unsubscribe token in every email template.

**Frontend (Next.js 14 App Router + TypeScript + Tailwind + Leaflet/OSM)**
- Executive Dashboard, Interactive Map (color-coded by score), Property Explorer, AI Ranking, Campaign Manager, HITL Approval Queue, Campaigns, CRM Kanban + Activity Timeline, Agent Monitoring Console, Reports.
- All map tiles use free OpenStreetMap tiles (no Mapbox key needed).

**Infrastructure**
- `docker-compose.yml` → PostgreSQL 16 + PostGIS 3.4 + Redis 7
- Alembic migration creating all 9 tables with proper GIST spatial indexes

---

## 🧰 Prerequisites (manual steps required from you)

| Tool | Why | Install |
|---|---|---|
| **Docker Desktop** | Runs Postgres+PostGIS+Redis | https://www.docker.com/products/docker-desktop/ |
| **Python 3.10+** | Backend runtime | https://www.python.org/downloads/ |
| **Node.js 20 LTS** | Frontend runtime | https://nodejs.org/ |

> Verified on Windows 11 with Python 3.10.11 and Node 24.6.0.

---

## 🚀 Quick start

```bash
# 1. Configure env
cp .env.example .env
# Edit .env and set a FRESH GEMINI_API_KEY (see "Gemini API key" note below)

# 2. Start infra (one-time after Docker Desktop is running)
docker compose up -d

# 3. Backend
cd backend
pip install -e .[dev]            # or: pip install -r requirements below
alembic upgrade head             # creates schema + PostGIS extension
cd ..
python scripts/seed_demo.py      # 30 demo properties in Tempe, AZ (offline-safe)
# OR
python scripts/seed_osm.py       # real OpenStreetMap fetch via Overpass

# 4. Start API
cd backend
uvicorn app.main:app --reload --port 8000

# 5. Start frontend (new terminal)
cd frontend
npm install
npm run dev

# 6. Open http://localhost:3000
```

API docs (Swagger UI): http://localhost:8000/docs

---

## 🔑 Gemini API key (IMPORTANT)

The key provided in the original brief was flagged by Google as **leaked** and returns `403 PERMISSION_DENIED`. The platform handles this gracefully: every agent falls back to a deterministic offline stub so you can demo end-to-end without an LLM key.

To get real AI output:

1. Visit https://aistudio.google.com/apikey
2. Create a new key
3. Put it in `.env`:
   ```
   GEMINI_API_KEY=your_new_key_here
   ```
4. Restart the backend

---

## 🗺️ Running the pipeline

Run the full 14-agent pipeline for every property:

```bash
python scripts/run_pipeline.py --all --limit 10
```

Or for a single property:

```bash
python scripts/run_pipeline.py --property <UUID>
```

Or trigger discovery only (Overpass fetch + reporting):

```bash
python scripts/run_pipeline.py --discovery --bbox -111.979,33.341,-111.899,33.401
```

You can also trigger any agent from the API:
- `POST /api/v1/agents/run/discovery` — body: `[min_lng, min_lat, max_lng, max_lat]`
- `POST /api/v1/agents/run/ceo`
- `POST /api/v1/agents/run/pipeline/{property_id}`

---

## 🧱 Project layout

```
.
├── docker-compose.yml              # postgres+postgis, redis
├── .env.example
├── README.md
├── docs/superpowers/specs/         # design spec
├── scripts/
│   ├── seed_demo.py                # 30 synthetic properties (offline-safe)
│   ├── seed_osm.py                 # real OSM fetch
│   └── run_pipeline.py             # full pipeline CLI
├── backend/
│   ├── pyproject.toml
│   ├── alembic/                    # migrations
│   └── app/
│       ├── main.py                 # FastAPI entry
│       ├── config.py
│       ├── db/                     # models + session
│       ├── schemas/                # Pydantic I/O
│       ├── agents/                 # 14 LangGraph agents + graph.py + llm.py
│       ├── services/               # OSM, owner_mock, geo, csv_export, scheduler
│       └── api/                    # FastAPI routers (10 routers, 33 routes)
└── frontend/
    ├── package.json
    └── app/                        # 12 routes
        ├── page.tsx                # Executive dashboard
        ├── map/                    # Leaflet
        ├── properties/             # list + detail
        ├── ranking/
        ├── outreach/               # + approvals/
        ├── campaigns/
        ├── crm/
        ├── agents/                 # Agent Console
        └── reports/
```

---

## 🔌 API surface

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/api/v1/properties` | Filter properties (state, county, zoning, score, status, q) |
| `GET` | `/api/v1/properties/{id}` | Full detail (owner, latest scores) |
| `PATCH` | `/api/v1/properties/{id}/status` | CRM lifecycle transition |
| `POST` | `/api/v1/properties/{id}/run-pipeline` | Full 14-agent pipeline |
| `GET` | `/api/v1/properties/{id}/insights` | Gemini-generated insights |
| `GET` | `/api/v1/owners` | List owners |
| `GET` | `/api/v1/outreach` | All outreach records |
| `GET` | `/api/v1/outreach/approvals` | HITL pending queue |
| `POST`| `/api/v1/outreach/personalize` | Trigger email agent |
| `PATCH`| `/api/v1/outreach/{id}` | Edit draft |
| `POST`| `/api/v1/outreach/{id}/approve` | Approve |
| `POST`| `/api/v1/outreach/{id}/reject` | Reject |
| `POST`| `/api/v1/outreach/export` | CSV batch export |
| `GET/POST` | `/api/v1/campaigns` | Campaigns |
| `GET` | `/api/v1/crm/pipeline` | Kanban columns |
| `GET` | `/api/v1/crm/activity` | Audit timeline |
| `GET` | `/api/v1/crm/summary` | Status counts |
| `GET` | `/api/v1/agents/runs` | Agent run list |
| `GET` | `/api/v1/agents/runs/{id}` | Full trace (input/output JSON) |
| `POST`| `/api/v1/agents/run/discovery` | Trigger Search agent |
| `POST`| `/api/v1/agents/run/ceo` | CEO plan |
| `POST`| `/api/v1/agents/run/pipeline/{id}` | Full pipeline |
| `GET` | `/api/v1/maps/heatmap` | GeoJSON weighted by score |
| `GET` | `/api/v1/maps/tiles/{z}/{x}/{y}.png` | OSM tile proxy with cache |
| `GET` | `/api/v1/reports/daily` | Daily KPI report |

Dev auth: send `Authorization: Bearer local-dev-token` (or skip in dev mode).

---

## 🧪 Manual prerequisites checklist

Before running:

- [ ] Docker Desktop installed and **running** (whale icon in taskbar)
- [ ] Python 3.10+ on PATH (`python --version`)
- [ ] Node 20+ on PATH (`node --version`)
- [ ] `.env` created with a **fresh** `GEMINI_API_KEY` (the original one is leaked)
- [ ] `docker compose up -d` succeeds (`docker compose ps` shows healthy containers)
- [ ] `alembic upgrade head` succeeds (creates 9 tables + PostGIS extension)
- [ ] `python scripts/seed_demo.py` shows `✓ Seeded 30 demo properties`

---

## 🛟 Troubleshooting

**`docker: command not found`** → Install Docker Desktop, restart terminal.

**`alembic upgrade head` fails with connection refused** → `docker compose ps` — postgres not ready yet. Wait ~10s and retry.

**Overpass API returns 503 / timeout** → The Search agent will fall back to a small synthetic dataset so the pipeline still runs.

**`403 PERMISSION_DENIED` from Gemini** → Your key is invalid or rate-limited. Generate a new one at https://aistudio.google.com/apikey. The platform continues to work in offline-stub mode regardless.

**Map blank** → OpenStreetMap tile servers may rate-limit. Use the proxy endpoint `/api/v1/maps/tiles/{z}/{x}/{y}.png` (already wired into the Map page's tile layer if you swap the URL).

**`pip install` runs out of disk** → The original development machine had ~4 MB free on `C:`. Move pip cache to a larger drive: `pip config set global.cache-dir "E:\\pip-cache"`.

---

## 🚧 Out of scope for v1 (deferred to Phase 2)

- Real ATTOM / CoreLogic / Regid parcel data (stubbed)
- Real Twilio voice calls / SendGrid email send (CSV export only)
- ElevenLabs / LiveKit realtime voice (script-only)
- SSO / OAuth (only local dev token)
- Multi-tenant row-level security
- Drone imagery, Maxar/Planet satellite
- Production deployment (Terraform, Kubernetes)

These are stubbed with mock/simulated data, clearly flagged in the UI (`simulated: true` on owners/AADT/calls).

---

## 📚 Documentation

- Design spec: [`docs/superpowers/specs/2026-07-19-cre-acquisition-platform-v1-design.md`](docs/superpowers/specs/2026-07-19-cre-acquisition-platform-v1-design.md)
- Original PRD: [`prd.md`](prd.md)

---

**Build status**
- Backend: 14 agents + 33 routes — imports cleanly ✅
- Frontend: 12 routes — `next build` succeeds ✅
- Migrations: 9 tables with PostGIS GIST indexes — ready ✅
- Offline fallback: verified (agents return valid JSON stubs when Gemini is unavailable) ✅
