# VeriFasal

**AI ground-truth corroboration for crop insurance claims.**

A farmer submits a geotagged crop-damage photo. Gemma 4 classifies the damage. We cross-check that classification against cached satellite vegetation-health data (NDVI) for the exact same plot and time window. If the two independent signals agree, the claim is corroborated automatically. If they disagree, it's flagged for human review — replacing the manual field visits that PMFBY (India's crop insurance scheme) relies on today.

> **Why this isn't "another crop disease detector":** There are hundreds of crop-disease classifiers. None solve the actual pain point — a farmer's damage photo has zero independent corroboration. VeriFasal's core contribution is the **fusion logic** that turns one weak signal (a phone photo) plus one weak signal (satellite NDVI) into one strong, auditable signal.

---

## Architecture

```
┌─────────────────┐        ┌──────────────────┐        ┌─────────────────┐
│  Capture Page    │  HTTP  │   FastAPI Backend │  HTTP  │   Gemini API     │
│  (mobile-web)    │──────▶ │                   │──────▶ │  (Gemma 4 e4b)   │
│  - camera input  │        │  /submit-claim    │        └─────────────────┘
│  - geolocation   │        │  /get-plots       │
└─────────────────┘        │  /get-claim/{id}  │        ┌─────────────────┐
                            │                   │───────▶│  Cached NDVI     │
┌─────────────────┐        │  Fusion engine    │        │  (JSON/SQLite)   │
│  Dashboard       │◀───── │                   │        └─────────────────┘
│  - map view      │  HTTP │  SQLite DB        │
│  - claim detail  │        │  (claims, plots)  │
│  - NDVI chart    │        └──────────────────┘
└─────────────────┘
```

Two frontends (React + Vite SPA), one FastAPI backend, one external API call (Gemma 4 via Gemini API), one local NDVI cache. No live satellite calls at demo time.

## Tech Stack

| Layer | Choice |
|---|---|
| **Model** | Gemma 4 (`gemma-4-e4b-it`) via hosted Gemini API |
| **Backend** | FastAPI (Python 3.11+), SQLite |
| **Frontend** | React + Vite, Tailwind CSS, React Router, react-leaflet, Chart.js |
| **Satellite data** | Pre-cached Sentinel-2 NDVI (fetched via Google Earth Engine) |
| **Auth** | JWT tokens, role-based (farmer / reviewer) |

---

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- A [Gemini API key](https://ai.google.dev) (free tier)

### Setup

```bash
# 1. Clone and configure environment
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# 2. Backend
cd backend
pip install -r requirements.txt

# 3. Frontend (build for production serving)
cd ../frontend
npm install
npm run build

# 4. Run (backend serves the frontend from frontend/dist)
cd ../backend
uvicorn main:app --reload --port 8000
```

Open `http://localhost:8000` in your browser.

### Environment Variables

```
GEMINI_API_KEY=<your-key-from-ai.google.dev>
DEMO_OFFLINE_MODE=false   # set "true" to skip live Gemini calls (uses cached responses)
```

---

## Demo Credentials

| Username | Password | Role | Plot |
|---|---|---|---|
| `ramen_das` | `verifasal2026` | farmer | plot_001 |
| `subal_mondal` | `verifasal2026` | farmer | plot_002 |
| `anita_biswas` | `verifasal2026` | farmer | plot_003 |
| `reviewer` | `verifasal2026` | reviewer | — |

- **Farmer flow:** Log in as a farmer → redirected to Capture Dashboard for your assigned plot → upload a photo → get a corroboration verdict.
- **Reviewer flow:** Log in as `reviewer` → see the Map Dashboard with color-coded plot pins → click a pin for claim detail, NDVI sparkline, and verdict.

---

## Claim Lifecycle

```
[Capture] → [Ingest] → [Classify] → [Corroborate] → [Fuse] → [Present]
```

1. **Capture** — Farmer uploads a geotagged photo via the mobile-web capture page.
2. **Ingest** — Backend validates the image and plot, creates a `processing` claim record.
3. **Classify** — Gemma 4 analyzes the photo and returns a damage category + confidence score (JSON mode).
4. **Corroborate** — Backend looks up cached NDVI time-series for the plot.
5. **Fuse** — Fusion engine compares photo classification against NDVI trend, produces a corroboration score + verdict.
6. **Present** — Dashboard renders the map, photo, AI verdict, NDVI sparkline, and verdict badge.

---

## Fusion Scoring

Each damage category maps to an expected NDVI signature:

| Category | Expected NDVI delta |
|---|---|
| `flood_waterlogging` | Drop ≥ 15% |
| `drought_water_stress` | Drop ≥ 10% |
| `pest_disease` | Drop 5–25% |
| `lodging` | Drop 5–15% |
| `healthy_no_damage` | Stable or rising (−5% to +15%) |

**Verdict thresholds:**
- **Auto-Approved** — corroboration score ≥ 0.75 (photo and satellite agree)
- **Flagged for Review** — score between 0.25 and 0.75
- **Auto-Rejected** — score ≤ 0.25 (signals clearly disagree)

When signals disagree, the corroboration score is **capped low** regardless of photo confidence — a 95%-confident photo claiming flood damage on a healthy NDVI plot will still be flagged. This asymmetry is the core product insight.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/submit-claim` | Submit a claim (multipart: `plot_id`, `image`, `latitude`, `longitude`, `captured_at`) |
| `GET` | `/get-plots` | List all demo plots with coordinates |
| `GET` | `/get-claims` | List all claims (reviewer only) |
| `GET` | `/get-claim/{id}` | Full claim detail including NDVI series |
| `POST` | `/auth/login` | JWT login |
| `GET` | `/auth/me` | Get current user from token |

---

## Database Schema (SQLite)

**`plots`** — 3 pre-seeded demo plots (plot_id, farmer_name, crop_type, lat/lon, area)

**`claims`** — One row per submitted claim (claim_id, plot_id, image_path, coordinates, timestamps, status, Gemma classification, NDVI delta, corroboration score, verdict reasoning)

**`ndvi_cache`** — Pre-populated NDVI time-series per plot (plot_id, date, ndvi value, source). Read-only during demo.

**Damage categories (fixed label set):** `flood_waterlogging`, `drought_water_stress`, `pest_disease`, `lodging`, `healthy_no_damage`

---

## Project Structure

```
VeriFasal/
├── backend/
│   ├── main.py              # FastAPI app, routes, static file serving
│   ├── auth.py              # JWT authentication & role guards
│   ├── database.py          # SQLite setup & table creation
│   ├── models.py            # Pydantic models
│   ├── gemma_client.py      # Gemma 4 API integration
│   ├── fusion.py            # Corroboration scoring engine
│   ├── ndvi_utils.py        # NDVI cache lookup utilities
│   └── requirements.txt
├── frontend/
│   ├── src/                 # React components, auth context, API client
│   ├── dist/                # Built frontend (served by backend)
│   ├── package.json
│   └── vite.config.js
├── data/                    # Claim images & cached NDVI data
├── seed_data.py             # Seeds demo plots & NDVI cache
└── .env.example
```

---

## What's Deliberately Out of Scope (Phase 1)

| Cut | Reason |
|---|---|
| Offline-first sync | Engineering time-sink with zero demo payoff |
| Native mobile app | Mobile-web achieves the same demo in a fraction of setup time |
| Multi-crop generalization | Architecture is crop-agnostic; only labels are crop-specific |
| Live satellite API calls | Sentinel-2 revisit latency + cloud cover = real failure risk on stage |
| Multi-model pipeline | One model doing one job well beats five done badly under time pressure |
| DPDP Act compliance | Correct long-term, irrelevant for a prototype |

---

## The Pitch

> "Right now, a PMFBY claim is one person's photo against another person's field visit — and the field visit usually doesn't happen in time. VeriFasal takes the farmer's photo, has Gemma 4 read the actual damage, and independently checks it against the plot's real satellite vegetation history. When they agree, the claim gets fast-tracked. When they don't, it's flagged — a human still makes the call, but now they're working from evidence instead of starting from zero."

**Anticipated questions:**
- **"What stops staging a photo?"** → Geotag + timestamp + NDVI cross-check. A staged photo can't fake a matching satellite vegetation trend.
- **"Only one crop?"** → By design for MVP. Fusion architecture is crop-agnostic; only the prompt labels are crop-specific.
- **"Cloudy days?"** → Known limitation. Phase 2: SAR (radar) data penetrates cloud cover.
