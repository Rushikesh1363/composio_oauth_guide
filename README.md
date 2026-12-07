# Composio OAuth Guide (OAuth Readiness & Setup Navigator)

> **Live Experience:** [[Live App URL](https://composio-oauth-guide-weld.vercel.app/#directory)]

An interactive OAuth 2.0 readiness library and live AI research agent that helps AI agent developers move smoothly from **Composio Managed Auth** prototypes to **custom production OAuth 2.0 credentials** (`client_id` + `client_secret`)—surfacing exact callback rules, least-privilege scopes, portal handoffs, and hidden review walls before launch.

---

## 1. Key Product & Architecture Decisions

### Hybrid Zero-Paid-API Grounded Research Agent + Deterministic Schema
Rather than relying on paid search grounding tools (which carry `0` Free-Tier quota and fail with `429 RESOURCE_EXHAUSTED` without billing), the backend implements a **3-layer $0 live documentation retrieval cascade** paired with **strict Pydantic v2 structured synthesis**:
1. **Tier 1 — Concurrent Portal Probing (`r.jina.ai`):** Probes up to 7 official developer portal & OAuth subpath URLs in parallel (including `.com` and `.app` domains such as `https://linear.app/developers/oauth-2-0-authentication`), validating for real OAuth documentation signals (`oauth`, `client_id`, `redirect`, `scope`, `authorization`).
2. **Tier 2 — DuckDuckGo HTML Fallback:** Runs automatically if Tier 1 finds 0 valid pages, unwrapping search redirects with BeautifulSoup, filtering social/forum noise (`reddit.com`, `medium.com`, `stackoverflow.com`, `youtube.com`), and extracting top official docs via Jina Reader.
3. **Tier 3 — Graceful Offline Degradation:** Never crashes or raises HTTP `500` if a provider blocks scrapers—synthesizes safely in `offline_knowledge` mode while strictly flagging unverified claims as `Verify in Portal`.
4. **Free-Tier Structured Synthesis + Automatic Model Fallback:** Uses `google-genai` with **zero paid search tools**, `temperature=0.1`, `response_schema=OAuthGuide`, and automatic retry from `GEMINI_MODEL` (`gemini-3.5-flash-lite`) to `GEMINI_FALLBACK_MODEL` (`gemini-3.8-flash`) on any `429`/`503`/`RESOURCE_EXHAUSTED` error.

### Plain-English `You Do in Portal` vs. `Agent Ready` Workflow Split
Headless browser automation breaks reliably on developer portals behind 2FA/passkeys, CAPTCHAs, DNS verification, and legal ToS attestations. Instead of fragile portal clicking, every setup timeline cleanly tags each step as either **`You Do in Portal`** (human-owned authentication, secret generation, legal URLs, app review submission) or **`Agent Ready`** (deterministic OAuth URLs, minimal scope configs, Composio Custom Auth Config JSON, and token refresh wiring)—paired with one-click **`Copy Agent Prompt`** for Cursor / Claude Code and a **`Ready-to-Use Composio Auth Config & Test URL`** snippet.

### Principle of Least Privilege (`Minimal Scopes`)
Requesting overly broad scopes is the #1 cause of unexpected security audits and enterprise rejections. Every guide audits minimal non-redundant scopes (`Low`, `Sensitive`, `Restricted`), explicitly flagging parent+child overlaps and scope choices that trigger multi-week reviews (e.g., `gmail.readonly` vs. `gmail.send`).

### Epistemic Honesty (`How We Verified This Guide`)
LLMs frequently hallucinate confident approval timelines when providers publish no SLA. Our post-synthesis code auditor enforces explicit 4-tier source confidence across every claim:
- **`Tested in Portal`** (`tested_live`): Verified directly inside the live developer console.
- **`Official Docs`** (`doc_verified`): Programmatically verified against an actual URL retrieved in Stage 1.
- **`Important Nuance`** (`corrected`) / **`Composio Standard`** (`platform_verified`): Real integration traps and first-party Composio constants (`https://backend.composio.dev/api/v3/toolkits/auth/callback`).
- **`Verify in Portal`** (`uncertain`): Unpublished review SLAs, dynamic pricing, or details not stated in retrieved docs—never presented as verified fact.

### Built Around Composio's Managed-to-Custom OAuth Funnel
Every guide connects directly to Composio's managed-auth lifecycle: surfacing **`Ready with Composio Auth`** for instant prototyping, pre-populating Composio's standard v3 callback (`https://backend.composio.dev/api/v3/toolkits/auth/callback`), and guiding teams to stay unblocked on Composio Managed Auth or provider Testing Mode while multi-week public reviews clear.

---

## 2. Local Setup Instructions

### Prerequisites
- Python 3.10+
- Node.js 18+ and npm
- A free Google AI Studio API key (`GEMINI_API_KEY`) for live guide generation *(the 5 pre-verified guides work immediately without an API key)*

### 1. Start the Backend (`backend/`)
```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env and set GEMINI_API_KEY=your_key_here

uvicorn main:app --reload --port 8000
```
The SQLite database (`backend/oauth_guides.db`) initializes and seeds the 5 pre-verified guides automatically on startup. Verify health at `http://localhost:8000/api/health` and Swagger docs at `http://localhost:8000/docs`.

### 2. Start the Frontend (`frontend/`)
Open a second terminal:
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open `http://localhost:5173`.

---

## 3. Production Deployment (Render + Vercel)

### Backend on Render (Web Service)
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
- **Environment Variables:**
  - `GEMINI_API_KEY` — Your free Google AI Studio key
  - `GEMINI_MODEL` — `gemini-3.5-flash-lite`
  - `GEMINI_FALLBACK_MODEL` — `gemini-3.8-flash`
  - `FRONTEND_URL` — Your deployed Vercel URL (e.g., `https://your-app.vercel.app`) — CORS also allows `https://*.vercel.app` and `http://localhost:5173` automatically.

### Frontend on Vercel
- **Root Directory:** `frontend`
- **Framework Preset:** Vite (`npm run build`, output directory `dist`)
- **SPA Routing:** Included in `frontend/vercel.json` so refreshing `/guide/github` or any deep permalink never returns `404`.
- **Environment Variables:**
  - `VITE_API_BASE_URL` — Your deployed Render backend URL (e.g., `https://your-backend.onrender.com`, no trailing slash required)

---

## 4. Limitations & Next Steps

### Known Limitations
- **Login-Walled Enterprise Portals:** Enterprise platforms whose OAuth docs or developer consoles sit behind partner contracts, NDAs, or paid admin logins (e.g., Salesforce Enterprise sandboxes, NetSuite, SAP, banking APIs) cannot be read by public web fetchers; the pipeline degrades gracefully and flags those claims as `Verify in Portal`.
- **Dynamic Third-Party Review Queue SLAs:** Providers rarely publish binding review turnaround guarantees (Google CASA labs, Slack Marketplace, Notion Public Review), so timelines remain estimates explicitly marked for portal confirmation.
- **Ephemeral SQLite on Free-Tier Containers:** Render Free instances reset local disk on redeploy/sleep; the 5 pre-verified guides auto-reseed on every boot, while newly generated guides persist for the container lifetime.

### Next Steps
- **Managed Postgres / Turso Persistence:** Swap SQLite in `backend/database.py` to Postgres or Turso for durable multi-region persistence of user-generated guides across deploys.
- **Live OAuth Callback Smoke-Tester:** Let developers test their `client_id` + redirect URI + scope string in a sandboxed dry-run check before submitting for public review.
- **Automated Doc Drift Monitoring:** Scheduled background re-audit of official OAuth URLs to detect deprecated scopes, token TTL changes, or console label shifts.
