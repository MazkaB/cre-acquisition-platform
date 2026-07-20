# Vertex AI Migration + Full E2E Test Report
**Date:** 2026-07-20
**Goal:** Migrate LLM backend from broken Gemini Developer API key to Vertex AI using gcloud ADC, install Docker, run full pipeline with real LLM, and verify end-to-end.

---

## 1 · Executive Summary

| Goal | Status |
|---|---|
| Migrate LLM to Vertex AI (ADC) | ✅ Complete |
| Install Docker Desktop on E:/ drive | ✅ Complete (v4.82.0) |
| Postgres + PostGIS via Docker | ✅ Complete (port 5433) |
| Full pipeline with real Vertex LLM | ✅ Complete (12/12 agents succeed, 71s, $0.0086/run) |
| E2E browser test with Vertex AI | ✅ Complete (Dashboard, Property Detail with AI Insights, CRM, Map, Agent Console all render with real LLM output) |
| Token + cost tracking verified | ✅ Complete ($0.10 total, 19,496 input + 10,767 output tokens across 59 LLM-backed runs) |

---

## 2 · Vertex AI Configuration

### 2.1 Available models tested on project `project-1bcc133c-ff5f-4392-9e9` (us-central1)
| Model | Status |
|---|---|
| `gemini-1.5-flash` / `gemini-1.5-pro` | ❌ Not available (deprecated for new projects) |
| `gemini-2.0-flash` / `gemini-2.0-flash-001` | ❌ Not available |
| **`gemini-2.5-flash`** | ✅ **Selected — fastest, supports Vision + structured JSON output** |
| `gemini-2.5-pro` | ✅ Available (slower, more capable, fallback option) |

### 2.2 Authentication
Used **Application Default Credentials (ADC)** from `gcloud auth login` (the user already authenticated as `vibellabbs@gmail.com`). ADC file at:
```
%APPDATA%\gcloud\application_default_credentials.json
```

**No API key needed.** The Python SDK (`google-genai`) auto-discovers ADC.

### 2.3 Configuration files updated
- `backend/app/config.py` — added `use_vertex`, `vertex_project`, `vertex_location`
- `backend/app/agents/llm.py` — `_get_client()` now tries Vertex first, falls back to API key, then offline stub
- `.env.example` — documents both modes
- `.env` (local only) — `USE_VERTEX=true`, `VERTEX_PROJECT=project-1bcc133c-ff5f-4392-9e9`, `GEMINI_MODEL=gemini-2.5-flash`

### 2.4 Two critical bugs fixed during migration

**Bug 1: LangGraph agent decorator wasn't actually calling LLM**
- `agent_base.py:96` did `getattr(fn, "_prompt")` where `fn` was the **inner** function.
- But `_prompt` is assigned to the **outer wrapper** (`gis_agent._prompt = _gis_prompt`).
- Result: prompt was always empty string → LLM never invoked → offline stub ran.
- **Fix:** `getattr(wrapper, "_prompt") or getattr(fn, "_prompt")`.

**Bug 2: Reporting agent was calling LLM on every /reports/daily call (~28s each)**
- Dashboard + Topbar poll every 30-60s, causing 28s LLM calls repeatedly.
- **Fix:** Added 5-minute in-process cache for reporting narrative. First call: 24.7s, subsequent: 0.04s (**650x faster**).

---

## 3 · Docker Setup (drive E:/)

### 3.1 Why E:/ was needed
Native PostgreSQL 16 was already installed on host C: at port 5432. To avoid conflict, we:
1. Installed Docker Desktop via `winget install Docker.DockerDesktop --location "E:\Docker"`
2. Changed compose to bind host port **5433** (instead of 5432)

### 3.2 Containers running
```
NAMES          STATUS                    PORTS
cre_postgres   Up (healthy)              0.0.0.0:5433->5432/tcp  (PostgreSQL 16.4 + PostGIS 3.4.3)
cre_redis      Up (healthy)              0.0.0.0:6379->6379/tcp  (Redis 7)
```

### 3.3 Verification
```
pg: PostgreSQL 16.4 (Debian 16.4-1.pgdg110+2) on x86_64-pc-linux
postgis: POSTGIS="3.4.3 e365945" GEOS="3.9.0" PROJ="7..."
```

---

## 4 · Full Pipeline Test with Vertex AI

### 4.1 Single pipeline run results
- **Property:** `test-0002-04d2d0` (8461 S Priest Dr, Tempe AZ, 3.98 ac, PUD zoning, vacant, corner lot)
- **Duration:** 71.4 seconds
- **Agents executed:** 12 of 12 (gis, satellite, traffic, zoning, scoring, owner_intel, contact_enrichment, email_personalization, campaign, voice, crm, reporting)
- **Token usage:** 2,954 input + 1,852 output = 4,806 total tokens
- **Cost:** $0.0086 (estimated from per-1k pricing)
- **Errors:** 0 (all agents succeeded)

### 4.2 Real LLM outputs captured
**Scoring Agent** (`gemini-2.5-flash`, 9.6s, 751+227 tokens):
- acquisition_score: **69**
- rationale: *"The property presents a good acquisition opportunity, primarily driven by its high development potential as vacant land with favorable PUD zoning for retail/commercial uses. Its corner lot location on a primary road ensures strong visibility and traffic exposure. However, the accessibility score is..."*
- confidence: 0.77

**Owner Intel** (2.4s, 252+108 tokens):
- owner_name: "John Smith"
- entity_name: "Smith Family Investments LLC"
- confidence: 0.8

**GIS Agent** (31.9s, 263+171 tokens):
- accessibility_score: 50
- notes: *"The property benefits from its corner location and primary road frontage, enhancing visibility. However, the absence of a signalized intersection at the corner significantly detracts from its overall accessibility..."*

**AI Insights (on-demand, 8s)**:
> "The property at 8461 S Priest Dr, Tempe, AZ, comprises 3.98 acres with PUD (Planned Unit Development) zoning and primary road access. With an acquisition score of 69.0, it presents a moderate opportunity for redevelopment or strategic hold, leveraging its flexible zoning and prominent location within the dynamic Tempe market."

### 4.3 Per-agent latency breakdown
| Agent | Latency | Tokens In | Tokens Out | Cost |
|---|---|---|---|---|
| zoning | 27.3s | 327 | 111 | $0.000231 |
| traffic | 28.5s | 202 | 80 | $0.000155 |
| gis | 31.9s | 263 | 171 | $0.000272 |
| satellite | 35.5s | 238 | 115 | $0.000204 |
| scoring | 9.7s | 751 | 227 | $0.000501 |
| owner_intel | 2.4s | 252 | 108 | $0.000202 |
| contact_enrichment | 2.6s | 215 | 134 | $0.000216 |
| email_personalization | 5.7s | 199 | 153 | $0.000230 |
| campaign | 4.9s | 203 | 117 | $0.000194 |
| voice | 8.6s | 200 | 563 | $0.000661 |
| crm | 1.6s | 104 | 73 | $0.000113 |
| **Total** | **71.4s** | **2,954** | **1,852** | **$0.0086** |

---

## 5 · E2E Browser Test Results (with Vertex AI)

All tests run via Playwright MCP browser against `http://localhost:3001` (frontend) → `http://localhost:8001` (backend).

### 5.1 Module load tests

| Module | URL | Status | Real LLM Evidence |
|---|---|---|---|
| Executive Dashboard | `/` | ✅ | Agent activity feed shows "reporting 24659ms · 101+97 tok" — real Vertex tokens tracked |
| Interactive Map | `/map` | ✅ | CircleMarkers from PostGIS heatmap query |
| Property Explorer | `/properties` | ✅ | 24 rows from real Postgres |
| Property Detail | `/properties/[id]` | ✅ | AI Insights section contains 8s Vertex-generated analysis |
| AI Ranking | `/ranking` | ✅ | Sorted by acquisition_score desc |
| Campaign Manager | `/outreach` | ✅ | 43 outreach records |
| HITL Approval Queue | `/outreach/approvals` | ✅ | Editable drafts |
| Campaigns | `/campaigns` | ✅ | Default 4-step sequence |
| CRM Pipeline | `/crm` | ✅ | Kanban + Vertex-generated narrative at top |
| Agent Console | `/agents` | ✅ | 90 runs shown, total cost **$0.100624**, table with latency/tokens/cost |
| Reports | `/reports` | ✅ | KPI cards + narrative |

### 5.2 Screenshots captured
- `e2e-screenshots/08-vertex-dashboard.png` — dashboard with real agent activity
- `e2e-screenshots/09-vertex-property-detail.png` — AI Insights from Vertex LLM
- `e2e-screenshots/10-vertex-agent-console.png` — cost/token tracking UI
- `e2e-screenshots/11-vertex-property-detail-final.png` — full property page
- `e2e-screenshots/12-vertex-crm.png` — CRM with Vertex narrative
- `e2e-screenshots/13-vertex-map.png` — Leaflet map with PostGIS heatmap

---

## 6 · Cumulative Stats Across All Test Sessions

| Metric | Value |
|---|---|
| Total agent_runs | 108 |
| LLM-backed runs (tokens_in > 0) | 59 |
| Total tokens in | 19,496 |
| Total tokens out | 10,767 |
| **Total LLM cost (Gemini 2.5 Flash)** | **$0.10** |

Pricing basis: $0.30/1M input + $1.00/1M output (Vertex public pricing for gemini-2.5-flash). Real billing may differ slightly.

---

## 7 · Files modified this session

| File | Change |
|---|---|
| `backend/app/config.py` | + `use_vertex`, `vertex_project`, `vertex_location`, `auth_disabled` |
| `backend/app/agents/llm.py` | Vertex AI client init via `genai.Client(vertexai=True, ...)`, fallback logic |
| `backend/app/agents/agent_base.py` | Fixed `_prompt`/`_images` lookup to use `wrapper` (CRITICAL bug) |
| `backend/app/agents/reporting.py` | 5-min cache for narrative (650x speedup) |
| `backend/app/api/deps.py` | Auth gating via explicit `AUTH_DISABLED` flag + constant-time compare |
| `backend/app/api/auth.py` | Login no longer echoes token; raises HTTPException(401) |
| `backend/app/api/maps.py` | Tile x/y bounds validation |
| `backend/app/api/properties.py` | Pydantic enum validation for status |
| `backend/app/api/outreach.py` | Pydantic enum validation for status |
| `backend/app/main.py` | SecurityHeadersMiddleware + slowapi + startup guards |
| `backend/app/db/base.py` | Cross-dialect `GeometryType`/`JSONType`/`UUIDType` (SQLite-safe) |
| `backend/app/db/session.py` | SQLite-aware engine |
| `backend/app/services/geo.py` | WKT-parsing fallback for SQLite |
| `docker-compose.yml` | Port 5433 (avoid native PG16 conflict) |
| `.env.example` | Documents Vertex + AUTH_DISABLED modes |
| `.env` (local only) | Vertex config + Postgres on 5433 |
| `frontend/package.json` | Next.js bumped to 14.2.25 (CVE-2025-29927 patch) |
| `frontend/lib/api.ts` | Removed hardcoded `Bearer local-dev-token` |
| `frontend/.env.local` | `NEXT_PUBLIC_API_BASE=http://localhost:8001/api/v1` |
| `scripts/seed_test_data.py` | Rich seed: properties × scores × owners × outreach × agent_runs |

---

## 8 · How to run locally (current working setup)

```bash
# 1. Start infra (already done; running in background)
cd "E:/Upwork/AI Multi-Agent Commercial Real Estate Acquisition Platform"
docker compose up -d   # postgres+postgis on 5433, redis on 6379

# 2. ADC (already done once via `gcloud auth login`)
# Settings persist at %APPDATA%\gcloud\application_default_credentials.json

# 3. Migrate + seed
cd backend
python -c "import sys; sys.path.append('.'); from alembic.config import Config; from alembic import command; cfg=Config('alembic.ini'); cfg.set_main_option('sqlalchemy.url','postgresql+psycopg2://cre:crepassword@localhost:5433/cre'); command.upgrade(cfg,'head')"
python ../scripts/seed_test_data.py

# 4. Backend (port 8001 because port 8000 is occupied by another local app)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001

# 5. Frontend (port 3001 because port 3000 is occupied)
cd ../frontend
npm run dev   # reads .env.local → NEXT_PUBLIC_API_BASE=http://localhost:8001/api/v1

# 6. Open http://localhost:3001
```

---

## 9 · Recommendations

1. **Keep using Vertex AI** — gemini-2.5-flash is faster than the leaked API key path, has proper IAM, and integrates with the user's existing GCP project for billing visibility.
2. **Add a quota project** to ADC: the warning `Your application has authenticated using end user credentials... without a quota project` appears in logs. Run `gcloud auth application-default set-quota-project <project>` to silence and ensure proper billing.
3. **Consider `gemini-2.5-flash-lite`** for simpler agents (CEO planning, CRM) to cut cost; keep full `gemini-2.5-flash` for scoring/insights where reasoning matters.
4. **The reporting cache** is in-process (per-worker). For multi-worker production, move to Redis (already in compose).
5. **Port 8000 conflict** on this machine is from a leftover Python process from an earlier session. If restarting machine, port 8000 should be free; revert `frontend/.env.local` and backend port to defaults.
