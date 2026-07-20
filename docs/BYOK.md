# Bring Your Own Key (BYOK)

The CRE Acquisition Platform is open-source and ships with **zero mandatory API keys**. You configure providers via the **Settings** UI (`/settings`) or via the REST API (`/api/v1/settings`).

This document lists every pluggable integration, how to obtain a key, and how to plug it in.

---

## Default behavior (no keys)

Out of the box, the platform works in a **demo / offline mode**:

- **LLM**: deterministic offline stub (no API calls). Agents produce sensible defaults but no real AI reasoning.
- **Parcel data**: OpenStreetMap via Overpass (no key required, rate-limited).
- **Owner data**: deterministic mock generator (`simulated=true` flag in DB).
- **Email**: drafts only, CSV export. No live send.
- **Voice**: scripts only, no live calls.
- **SMS**: drafts only.

This is enough to evaluate the platform and run the demo dataset. To unlock real AI + live email + real parcel data, configure keys below.

---

## 1. LLM Provider (required for real AI)

Pick **one** provider. Edit via `Settings` UI → `LLM` category.

### Option A: Vertex AI (recommended)
Uses Application Default Credentials (ADC) — no API key needed in env.

```bash
# One-time setup
gcloud auth login
gcloud auth application-default login
gcloud config set project YOUR_GCP_PROJECT_ID
```

Then in Settings:
- `llm.provider` = `vertex`
- `llm.vertex.project` = your GCP project ID
- `llm.vertex.location` = `us-central1` (or your region)
- `llm.model` = `gemini-2.5-flash` (cheapest) or `gemini-2.5-pro` (more capable)

**Enable in GCP:** `aiplatform.googleapis.com` API.

### Option B: Gemini Developer API
- Get a key: https://aistudio.google.com/apikey
- In Settings:
  - `llm.provider` = `gemini`
  - `llm.gemini.api_key` = your key
  - `llm.model` = `gemini-2.5-flash` (or any Gemini model)

### Option C: Offline stub
- `llm.provider` = `offline`
- No key needed. Useful for tests/demos without internet.

**Coming soon:** OpenAI (`gpt-4o-mini`), Anthropic (`claude-3-5-sonnet`). Settings keys already defined (`llm.openai.api_key`, `llm.anthropic.api_key`) — wiring in progress.

---

## 2. Parcel Data (optional — defaults to free OSM)

Pick a provider for richer parcel data (boundaries, APN, owner, last sale, tax).

### OpenStreetMap (default, free)
- `parcel.provider` = `osm`
- No key. Uses Overpass API (3-endpoint fallback).
- Limitation: no parcel polygons or owner data.

### Regrid (paid, US coverage)
- Get a key: https://regrid.com/api
- In Settings:
  - `parcel.provider` = `regrid`
  - `parcel.regrid.api_key` = your key
- Returns: parcel geometry, APN, owner of record, land use, acreage.

### ATTOM (paid, US coverage)
- Get a key: https://api.developer.attomdata.com
- In Settings:
  - `parcel.provider` = `attom`
  - `parcel.attom.api_key` = your key
- Returns: parcel + valuation + owner + tax history + sales history.

**Note:** Provider switching is implemented in `backend/app/services/settings_service.py:parcel_config()`. The actual adapter classes (RegridProvider, AttomProvider) are stubbed — contributors welcome, see `CONTRIBUTING.md`.

---

## 3. Email (optional — defaults to CSV export)

### CSV export (default, no key)
- `email.provider` = `csv`
- Drafts are written to the Approval Queue. After approval, "Export CSV" downloads a file you can hand off to any email service.

### SMTP (live send, BYO server)
- `email.provider` = `smtp`
- `email.smtp.host` = e.g. `smtp.gmail.com`
- `email.smtp.port` = `587` (STARTTLS) or `465` (SSL)
- `email.smtp.username` = your full email address
- `email.smtp.password` = app-specific password (NEVER your real password)
- `email.from_address` = sender address shown to recipients
- `email.from_name` = display name

**Gmail setup:**
1. Enable 2FA on your Google account
2. Visit https://myaccount.google.com/apppasswords
3. Generate an app password for "Mail"
4. Use that as `email.smtp.password`

**Compliance built-in:**
- DNC-listed owners are skipped automatically (TCPA)
- Every email includes unsubscribe footer (CAN-SPAM)
- Every send writes an `audit_logs` row
- `List-Unsubscribe` email header added

---

## 4. SMS / Voice (optional — default disabled)

### Live voice/SMS disabled (default)
- `voice.enabled` = `false`
- Voice agent produces call scripts only; no live calls. SMS drafts exportable via CSV.

### Twilio (live SMS + voice)
- Get credentials: https://console.twilio.com
- In Settings:
  - `voice.enabled` = `true`
  - `twilio.account_sid` = your Account SID
  - `twilio.auth_token` = your Auth Token
  - `twilio.from_number` = your Twilio number (E.164 format)

**Compliance warning:** Live AI voice calls to wireless numbers without prior express consent violate TCPA. Use only after legal review. DNC scrubbing is automatic but not sufficient on its own.

---

## 5. Scoring (customizable per investment thesis)

Edit `Settings → Scoring`:
- `scoring.weights` — JSON of weight per sub-score (must sum to 1.0)
- `scoring.threshold` — minimum score for outreach (default: 60)

**One-click presets** (UI buttons in Settings page):
- Retail Pad (traffic-heavy)
- QSR / Quick-Service Restaurant (traffic + visibility)
- Industrial (development + accessibility)
- Multifamily (population + income)

---

## Verifying your configuration

After editing Settings:

1. **LLM check** — Settings page shows green "✓ configured" or red "⚠ missing" badge. Or via API:
   ```bash
   curl http://localhost:8001/api/v1/settings/summary/llm
   # → {"provider":"vertex","model":"gemini-2.5-flash","has_key":true}
   ```

2. **End-to-end test** — open a property → click "Run Full Pipeline" → check Agent Console for non-zero token counts (real LLM call) vs 0 tokens (offline stub).

3. **Email test** — Approve an outreach draft → click "Send" (only visible when `email.provider=smtp`) → check inbox + audit log.

---

## Environment variable fallback

If the settings table doesn't exist yet (e.g. before first migration), the LLM client falls back to environment variables from `.env`:

```bash
# .env (alternative to Settings UI)
USE_VERTEX=true
VERTEX_PROJECT=your-gcp-project
GEMINI_API_KEY=optional-fallback
GEMINI_MODEL=gemini-2.5-flash
```

But for production / open-source use, the Settings UI is the canonical source — env vars exist only for bootstrapping.

---

## Security

- All secrets stored in the `settings` table with `is_secret=true` flag.
- API responses mask secrets with `••••••••` unless explicitly requested with `?unmask=true`.
- The Settings UI never displays the underlying value; on save, the mask is detected and the stored value preserved.
- `SECRET_KEY` (in `.env`) is reserved for future field-level encryption at rest.
- Never commit `.env` to git. The `.env.example` file contains placeholders only.
