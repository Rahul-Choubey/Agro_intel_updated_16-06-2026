# AgroIntel — Technical Documentation

> **Honesty notice.** This document describes what is *actually built today*. Where data is curated, seeded, or synthetic, this document says so plainly. Where a component is a deterministic rules engine rather than a machine-learning model, it is labelled as a rules engine. The MVP is built on **publicly available agricultural data and curated demonstration values**; it does not currently ingest live commercial sales data.

---

## 1. System Architecture Overview

### Actual tech stack

| Layer | Choice | Version / Notes |
|---|---|---|
| Frontend | **React 19** (Create React App + CRACO), React Router 7, TanStack Query 5, Tailwind CSS 3 | not Next.js — runs as an SPA |
| Maps | **MapLibre GL JS** (via `react-map-gl`), CARTO dark raster basemap (free, no API key) | district polygons rendered imperatively + HTML labels via `<Marker>` |
| Charts | **Recharts** | line, bar, area, pie, composed |
| Icons | **@phosphor-icons/react** | duotone / fill weights |
| Backend | **FastAPI** (Python 3, Uvicorn, async) | single `server.py` + `app/` helpers |
| Database | **MongoDB** (single database, via **Motor** async driver) | not Postgres — the spec asked for Postgres but the platform ships with Mongo; collection design mirrors the relational schema |
| Auth | **JWT (Bearer)** with **bcrypt** password hashing (PyJWT) | tokens are stored in `localStorage` and sent as `Authorization: Bearer <token>` |
| LLM | **Anthropic Claude Sonnet 4.5** (`claude-sonnet-4-5-20250929`) via the `emergentintegrations` library and the Emergent Universal LLM key | used only for natural-language intent classification |
| Deployment | Kubernetes preview pod on Emergent — Uvicorn at `0.0.0.0:8001`, CRA dev server at `:3000`, ingress strips `/api/*` to backend | hot-reload enabled in preview |

### How the pieces connect

```
                    ┌──────────────────────────────────────────┐
                    │  Browser (React SPA, port 3000 in dev)   │
                    │  - Dashboard / Molecules / ESG / Pest /  │
                    │    Stock / Settings / Ask AgroIntel      │
                    └──────────────────────────────────────────┘
                                       │
                                       │  HTTPS, Bearer JWT
                                       │  baseURL = REACT_APP_BACKEND_URL/api/v1
                                       ▼
                    ┌──────────────────────────────────────────┐
                    │  FastAPI (port 8001)                      │
                    │  /api/v1/*  — 30 endpoints                │
                    │  ─ JWT auth (bcrypt + PyJWT)              │
                    │  ─ Pydantic validation                    │
                    │  ─ CORS open for the preview origin       │
                    └──────────────────────────────────────────┘
                          │                              │
        Motor async       │                              │  emergentintegrations
        Mongo driver      ▼                              ▼  (Anthropic provider)
                    ┌──────────────────┐         ┌──────────────────────────┐
                    │  MongoDB         │         │  Claude Sonnet 4.5       │
                    │  db = agrointel  │         │  ─ INTENT classifier only │
                    │  13 collections  │         │  ─ Returns JSON intent +  │
                    │  ~5,000 docs     │         │    parameters             │
                    └──────────────────┘         │  ─ Backend executes the   │
                                                 │    safe read-only query   │
                                                 └──────────────────────────┘
```

### Deployment

- The MVP runs in an Emergent preview pod. Backend and frontend are managed by `supervisord`.
- `REACT_APP_BACKEND_URL` is the publicly accessible HTTPS preview URL; the ingress routes any path beginning with `/api` to the backend on port 8001.
- Environment variables live in `/app/backend/.env` (`MONGO_URL`, `DB_NAME`, `JWT_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ANALYST_EMAIL`, `ANALYST_PASSWORD`, `EMERGENT_LLM_KEY`) and `/app/frontend/.env` (`REACT_APP_BACKEND_URL`).
- Database seeding runs on FastAPI startup (`@app.on_event("startup") → seed_all(db, force=False)`). It is **idempotent**: each collection is only populated if it is empty.
- An admin endpoint `POST /api/v1/admin/reseed` (auth-gated, admin role only) drops the seeded collections and rebuilds them with `force=True`. User accounts are preserved across reseeds.

---

## 2. Database — Full Reference

**Database type:** MongoDB (one database, default name `agrointel`). All ObjectIds are excluded from API responses via projection (`{"_id": 0}`). Cross-collection relationships use simple integer or string keys (we did not implement DBRefs or `$lookup` joins at the database layer — joins are done in Python after `find()` calls).

| Collection | Approx. records seeded | Purpose |
|---|---:|---|
| `districts` | 13 | 12 Punjab districts + 1 "state total" row |
| `crops` | 15 | Reference crop list |
| `active_ingredients` | 35 | Pesticide molecules registry |
| `products` | 50 | Branded formulations of those molecules |
| `pests` | 10 | Major pests with affected crops |
| `consumption` | 975 | District × AI × crop consumption rows for 2024 |
| `forecasts` | 2,160 | 15 top molecules × 12 districts × 12 months ahead |
| `pest_risk` | 1,440 | 10 pests × 12 districts × 12 weeks ahead |
| `esg_rules` | 8 | The 8 ESG / regulatory rules |
| `mrl` | 80 | Maximum Residue Limits (20 molecule × crop combos × 4 markets) |
| `regulatory_status` | 140 | 35 molecules × 4 jurisdictions (IN, EU, US, JP) |
| `molecule_recommendations` | 38 | Curated pest × crop → ranked molecules |
| `stock_recommendations` | 120 | Top 10 molecules × 12 districts |
| `esg_decision_log` | grows with use | Audit log of every ESG check run by a user |
| `users` | 2 (admin + analyst) | Application users |

### Field reference per collection

#### `districts`
```
district_id      Int     primary integer key
district_name    Str     display name
state_name       Str     always "Punjab"
centroid_lat     Num     latitude (used for label placement and popups)
centroid_lng     Num     longitude
is_state_total   Bool    true for the aggregate "Punjab (State Total)" row
```

#### `crops`
```
crop_id          Int     primary key
crop_name        Str
crop_category    Str     cereal | fibre | vegetable | pulse | oilseed | cash
season           Str     kharif | rabi | zaid | perennial
gdd_base_temp_c  Num     base temperature for growing-degree-days (informational; not used in any calc today)
```

#### `active_ingredients`
```
ai_id              Int     primary key
ai_name            Str     e.g. "Imidacloprid"
category           Str     Insecticide | Fungicide | Herbicide | PGR | Bio
cas_number         Str?    e.g. "138261-41-3" (null for bio agents)
moa_class          Str     e.g. "IRAC 4A Neonicotinoid"
who_hazard_class   Str     Ia | Ib | II | III | U
pan_hhp_flag       Bool    True if listed on PAN International HHP list
stockholm_pop_flag Bool    True if a Stockholm Convention POP
india_status       Str     registered | restricted | banned
description        Str     one-sentence description
```

#### `products`
```
product_id          Int   primary key
product_name        Str   e.g. "Imidacloprid 17.8% SL"
ai_id               Int   → active_ingredients.ai_id
concentration_pct   Num
formulation_type    Str   SL | SC | WP | WG | EC | etc.
ndp_price_inr       Num   INR per litre/kg
manufacturer        Str
```

#### `pests`
```
pest_id          Int
pest_name        Str   e.g. "Brown Plant Hopper"
pest_code        Str   e.g. "BPH"
affected_crops   Str   semicolon-separated list (denormalised on purpose)
description      Str
```

#### `consumption`
```
district_id      Int   → districts.district_id (district_id=1 holds state-total aggregates)
ai_id            Int   → active_ingredients
crop_id          Int   → crops
year             Int   always 2024 in current seed
volume_kl        Num   kilolitres / metric tonnes (treated as the same unit for demo)
value_inr_lakh   Num   value in lakhs of rupees
```

#### `forecasts`
```
ai_id              Int    → active_ingredients
district_id        Int    → districts
target_month       Str    ISO date "YYYY-MM-01"
predicted_volume   Num    KL
lower_ci           Num    = predicted_volume × 0.8 (a fixed ±20 % band, not a statistical CI)
upper_ci           Num    = predicted_volume × 1.2
demand_index       Str    HIGH | MEDIUM | LOW (thresholded from predicted_volume)
```

#### `pest_risk`
```
district_id   Int    → districts
pest_id       Int    → pests
crop_id       Int    → crops
week_start    Str    ISO date — week beginning
risk_score    Num    0–10
risk_level    Str    LOW (<3) | MODERATE (3–5) | HIGH (5–7.5) | SEVERE (≥7.5)
```

#### `esg_rules`
```
rule_id        Int
rule_code      Str    WHO_IA_IB | PAN_HHP | STOCKHOLM_POP | EU_BANNED |
                     EU_RESTRICTED | MRL_EXCEEDED | INDIA_BANNED | INDIA_RESTRICTED
rule_name      Str    human-readable label
description    Str
severity       Str    RED | AMBER (GREEN_OK reserved for future use)
version        Int    always 1 today
valid_from     Str    ISO date "2024-01-01"
valid_to       Str?   null = currently in force
```

#### `mrl` (Maximum Residue Limit)
```
ai_id            Int   → active_ingredients
crop_id          Int   → crops
country_code     Str   EU | US | JP | IN
mrl_mg_per_kg    Num
```

#### `regulatory_status`
```
ai_id           Int   → active_ingredients
jurisdiction    Str   IN | EU | US | JP
status          Str   registered | restricted | banned | under_review
effective_date  Str   ISO date
notes           Str   regulator-style summary text
```

#### `molecule_recommendations`
```
pest_id        Int   → pests
crop_id        Int   → crops
ai_id          Int   → active_ingredients
efficacy_pct   Num   0–100, curated
esg_score      Int   0–100, curated
rank           Int   1 = top pick
rationale      Str   curated free-text rationale
```

#### `stock_recommendations`
```
ai_id              Int   → active_ingredients
district_id        Int   → districts
recommended_units  Num   units (litres or kg-equivalent)
priority_score     Num   0–100
action             Str   ACT_NOW (>75) | MONITOR (50–75) | HOLD (<50)
reasoning          Str   stored at seed time (now overwritten at request time — see §4)
horizon_weeks      Int   12
```

#### `esg_decision_log`
```
id               Str   uuid
user_id          Str   → users.id
ai_id            Int
target_market    Str   EU | US | JP | IN
decision         Str   GREEN | AMBER | RED
rules_fired      List  list of rule_code strings
created_at       Str   ISO timestamp
```

#### `users`
```
id                Str   uuid
email             Str   lowercased, unique index
hashed_password   Str   bcrypt hash
full_name         Str
role              Str   admin | analyst
company           Str?
created_at        Str   ISO timestamp
```

---

## 3. Data Provenance — Where the Data Actually Comes From

**Top-level honest summary:** AgroIntel's MVP is **not connected to any live commercial sales feed, live weather API, live regulatory database, or live pest-surveillance system**. The dataset is a mix of:

- **Real, factual reference data** that is correct as-of the project's research cut-off (molecule names, CAS numbers, MoA classes, WHO classes, the existence of EU bans on certain molecules).
- **Curated/seeded demonstration data** — values written by hand to tell a coherent demo story (the 38 molecule recommendations, the 8 ESG rules, the descriptive notes on regulatory status, the demo user accounts).
- **Procedurally-generated illustrative data** — values produced by a deterministic Python script using `random.seed(42)` and hand-designed bias factors so the demo looks realistic (consumption volumes, forecast curves, pest-risk scores, stock priority scores).

Nothing here was scraped, fetched at run-time, or trained from a real dataset. The advantage is that the demo is fully reproducible; the limitation is that the numbers are illustrative, not measured.

### Category-by-category provenance

| Category | What it is | Provenance | What's real vs illustrative |
|---|---|---|---|
| **Districts** | The 12 Punjab districts + a state-total row | **Real**, hand-entered names and approximate centroid coordinates. Polygon boundaries (`/app/frontend/src/lib/punjab_districts.geo.json`) were derived from a public open-source India districts GeoJSON, then simplified to 3-decimal precision (~7.7 KB). | District names, locations and shapes are real. |
| **Crops** | 15 representative crops | **Real** crop names, real seasons, real GDD base temperatures from agronomy references. | All real. |
| **Active Ingredients (molecules)** | 35 real pesticide molecules | **Real** — names, CAS numbers, MoA classes (IRAC / FRAC / HRAC), WHO hazard classes, PAN HHP flag, Stockholm POP flag, India status. Descriptions are one-sentence summaries written by the author based on publicly known information. | All factual. India status for Chlorpyrifos, Glyphosate, Fipronil etc. reflects actual CIBRC restrictions. |
| **Products** | 50 branded formulations | **Real product names** (e.g. "Imidacloprid 17.8% SL", "Tricyclazole 75% WP") and **real manufacturer names** (Bayer, UPL, Syngenta, PI Industries, Rallis, etc.). **Prices (₹) are illustrative** order-of-magnitude figures, not live MRP data. | Product/manufacturer names: real. Prices: illustrative. |
| **Pests** | 10 major pests with affected crops | **Real** common names, codes (BPH, WF, PBW…) and descriptions. | All real. |
| **Consumption** | District × molecule × crop × year volumes and values | **Procedurally generated** in `_build_consumption()` using deterministic random ranges, with hand-tuned bias factors so Bathinda is cotton-heavy (×1.5–2.5), Sangrur/Ludhiana are rice-heavy, and Mansa/Moga are lighter. `value_inr_lakh = volume_kl × price / 100`. | **Illustrative only.** Do not quote these numbers as actual sales. The relative shape (cotton-heavy in Bathinda, rice-heavy in Ludhiana/Sangrur) is broadly representative of Punjab. |
| **Weather** | (Schema designed for daily weather rows.) | **Not seeded in MVP.** The `fct_weather_daily` table was specified but is not currently populated; the dashboard does not consume weather. | Placeholder schema; no data. |
| **Forecasts** | 12 months ahead per molecule × district | **Procedurally generated** in `_build_forecasts()`. See §4 for the exact formula. The "confidence interval" is a fixed ±20 % band around the predicted value, not a statistical CI. | **Illustrative.** Shape is seasonal-realistic; numbers are not from a trained model. |
| **Pest risk** | Weekly risk score per pest × district | **Procedurally generated** in `_build_pest_risk()` with a hand-coded `bias_map` that places BPH outbreaks in Sangrur/Ludhiana and Whitefly outbreaks in Bathinda. See §4. | **Illustrative.** Hot zones are based on agronomic knowledge of Punjab; numbers are not from surveillance. |
| **ESG rules** | 8 deterministic rules | **Curated.** Encodes WHO Ia/Ib bans, PAN HHP listing, Stockholm POPs, EU bans/restrictions, MRL risk, and CIBRC bans/restrictions. | The rules themselves correspond to real regulatory frameworks. |
| **MRL values** | 20 molecule × crop combos across 4 markets | **Curated** with deliberately low EU MRLs for Chlorpyrifos on Rice (0.01), Tricyclazole on Basmati (0.01), Carbendazim, etc., to drive AMBER/RED ESG outcomes that match real-world export concerns. Other MRLs are illustrative. | EU MRL low-values reflect real regulatory practice; specific numbers are illustrative. |
| **Regulatory status** | 35 molecules × 4 jurisdictions | **Curated** — neonicotinoids set to `restricted` in EU, Chlorpyrifos `banned` in EU and `restricted` in IN/US, Tricyclazole `restricted` in EU/JP (basmati). | Reflects real, publicly-known regulatory positions. The free-text "notes" are summary phrasings, not direct quotes. |
| **Molecule recommendations** | 38 ranked rows across 10 pest × crop combos | **Hand-curated** by the author. Each (pest, crop) bucket has 3–5 ranked molecules with hand-written efficacy %, ESG score, and rationale. | The ranking and ESG positioning reflect genuine industry practice (ESG-safe options like Pymetrozine, Chlorantraniliprole, Spinosad ranked higher than neonicotinoids for export-bound crops). The exact efficacy/ESG numbers are illustrative. |
| **Stock recommendations** | 120 rows | **Procedurally generated** — see §4. Priority scores are random within bias bands; reasoning text is now computed live from real pest + forecast lookups. | Scores: illustrative. Reasoning: dynamically reflects the underlying (illustrative) pest_risk and forecast data. |
| **Users** | Admin + Analyst | **Seeded** with credentials from environment variables. | Demo accounts only. |

---

## 4. The Intelligence Engines — How Each One Actually Works

### 4.1 ESG & Regulatory Scoring Engine

**What it is:** A **deterministic rules engine.** No machine learning. No probabilities. Same input → same output every time. Auditable line-by-line.

**Code:** `/app/backend/app/esg.py`, function `evaluate_esg()`.

**Why a rules engine:** Compliance decisions must be explainable to a regulator. Every Green/Amber/Red verdict comes with the exact list of rules that fired, so an auditor can trace the call back to a specific regulatory fact about the molecule.

**The 8 rules**

| # | Code | Description | Severity | Trigger |
|---|---|---|---|---|
| 1 | `WHO_IA_IB` | WHO Class Ia/Ib (extremely / highly hazardous) | **RED** | `who_hazard_class ∈ {"Ia", "Ib"}` on the molecule |
| 2 | `PAN_HHP` | PAN Highly Hazardous Pesticide listing | **AMBER** | `pan_hhp_flag = true` |
| 3 | `STOCKHOLM_POP` | Stockholm Convention POP | **RED** | `stockholm_pop_flag = true` |
| 4 | `EU_BANNED` | EU non-approval | **RED** | `regulatory_status[EU].status == "banned"` AND target market is EU |
| 5 | `EU_RESTRICTED` | EU restricted use | **AMBER** | `regulatory_status[EU].status == "restricted"` AND target market is EU |
| 6 | `MRL_EXCEEDED` | MRL risk (heuristic) | **AMBER** | Any MRL row for the molecule × target market is below 0.05 mg/kg |
| 7 | `INDIA_BANNED` | CIBRC ban | **RED** | `active_ingredient.india_status == "banned"` |
| 8 | `INDIA_RESTRICTED` | CIBRC restriction | **AMBER** | `active_ingredient.india_status == "restricted"` |

> Note on rule 6 (`MRL_EXCEEDED`): in this MVP it is a **proxy heuristic**, not a true exposure assessment. "Any MRL value below 0.05 mg/kg in the target market" is used as a stand-in for "residue risk likely". A production version would calculate dietary exposure from typical application rates.

**Decision logic (Python)**

```python
has_red   = any(f["severity"] == "RED"   for f in fired)
has_amber = any(f["severity"] == "AMBER" for f in fired)
decision = "RED" if has_red else ("AMBER" if has_amber else "GREEN")
```

**Score logic (Python)**

```python
score = 100
for f in fired:
    if f["severity"] == "RED":   score -= 40
    elif f["severity"] == "AMBER": score -= 15
score = max(0, score)
```

**Worked example: Chlorpyrifos × EU**

- `pan_hhp_flag = true` → fires `PAN_HHP` (AMBER, −15)
- `regulatory_status[EU] = banned` → fires `EU_BANNED` (RED, −40)
- MRL on rice in EU = 0.01 mg/kg → fires `MRL_EXCEEDED` (AMBER, −15)
- `india_status = restricted` → fires `INDIA_RESTRICTED` (AMBER, −15)
- One RED rule present → decision = **RED**
- Score = 100 − 40 − 15 − 15 − 15 = **15 / 100**

Every check that a user runs is written to `esg_decision_log` along with the user id, ai id, target market, decision and rules fired. This collection is the audit trail.

### 4.2 Demand Forecast

**What it is:** **Pre-computed seeded values following a deterministic seasonal pattern.** It is **not** a trained forecasting model. No Prophet, no ARIMA, no LSTM. The values are written into MongoDB once at seed time and served unchanged from `/api/v1/forecast` and `/api/v1/molecules/{id}/forecast`.

**Code:** `/app/backend/app/seed.py`, function `_build_forecasts()`.

**Generation logic** (per molecule × district × month for the next 12 months):

```python
if category == "Insecticide":
    factor = 1.5 if month in (6, 7, 8, 9) else 0.6   # kharif peak
elif category == "Fungicide":
    factor = 1.6 if month in (7, 8, 9) else 0.5      # monsoon peak
elif category == "Herbicide":
    factor = 1.4 if month in (5, 6, 11, 12) else 0.7 # early-season peak
else:
    factor = 1.0

base = random.uniform(5, 40) * factor
predicted_volume = round(base, 3)
lower_ci = predicted_volume * 0.8     # fixed ±20 % band
upper_ci = predicted_volume * 1.2
demand_index = "HIGH"   if predicted_volume > 25 else \
               "MEDIUM" if predicted_volume > 12 else \
               "LOW"
```

`random.seed(42)` is set at module load, so the numbers are **reproducible** across restarts.

**What's honest about this:**
- The seasonality shape is real and reflects Indian agronomy (insecticides peak with kharif, fungicides with monsoon, herbicides at land prep and rabi sowing).
- The numeric levels and the ±20 % "CI" band are illustrative — they are not derived from historical data and they have no statistical meaning.
- A production replacement would feed historical district-month consumption into a real forecasting model (Prophet / SARIMAX / a gradient-boosted regression) and return genuine prediction intervals.

### 4.3 Pest Risk Scores

**What it is:** **Pre-computed seeded values** with a hand-coded `bias_map` overlaying agronomic knowledge of Punjab. **Not** computed from weather, not from surveillance feeds.

**Code:** `/app/backend/app/seed.py`, function `_build_pest_risk()`.

**Generation logic** (per pest × district × week for 12 weeks):

```python
bias_map = {
    (1, 13): 7.8, (1, 9): 7.4, (1, 7): 6.8,   # BPH high in Sangrur, Ludhiana, Jalandhar
    (2, 3): 7.9, (2, 4): 6.7, (2, 10): 6.4,    # Whitefly high in Bathinda, Ferozepur, Mansa
    # ... etc. for other pest × district hot zones
}
base = bias_map.get((pest_id, district_id), random.uniform(1.5, 4.5))
w_factor = 1 + 0.15 * (week % 6)               # gentle oscillation
score = min(10.0, base * w_factor + random.uniform(-0.4, 0.4))
level = "LOW"      if score < 3   else \
        "MODERATE" if score < 5   else \
        "HIGH"     if score < 7.5 else "SEVERE"
```

**What's honest about this:**
- The choice of hot zones (BPH in Sangrur/Ludhiana, Whitefly in Bathinda, etc.) reflects real agronomic patterns in Punjab.
- The week-to-week curve shape is procedural — it rises and plateaus by construction; it is not weather-driven.
- A production replacement would compute risk from temperature × rainfall × humidity using validated pest models (e.g. degree-day accumulation for BPH) plus state surveillance data.

### 4.4 Molecule Recommendation Ranking

**What it is:** **Curated, hand-written rankings stored in `molecule_recommendations`.** There is no ranking algorithm at request time — the API simply returns the rows for the given `(pest_id, crop_id)` ordered by the stored `rank` field.

**Code:** `/app/backend/app/seed.py`, function `_build_molecule_recommendations()`.

**What is curated:** for each of 10 (pest, crop) buckets, the author selected 3–5 molecules and assigned:
- `efficacy_pct` (0–100): based on industry knowledge of which molecules work on which pests.
- `esg_score` (0–100): roughly mirrors the molecule's ESG profile — ESG-safe options like Pymetrozine, Chlorantraniliprole, Spinosad get high scores; neonicotinoids and OPs get lower scores.
- `rank`: integer 1 = top pick, prioritising molecules that combine high efficacy with high ESG.
- `rationale`: free-text reason including an explicit resistance-rotation note (added globally at the end of each rationale: "Always rotate MoA every 2-3 sprays to manage resistance.").

**What's honest about this:** The ranking logic is editorial, not algorithmic. The intent is for a future iteration to compute the ranking dynamically from molecule × pest efficacy data (e.g. ICAR field-trial summaries) combined with the molecule's live ESG score.

### 4.5 Stock Placement Priority

**Two layers:**

(a) **The `priority_score` stored in the database is procedurally generated**, with hand-coded biases.

```python
base = random.uniform(30, 70)
if district_id in (3, 9, 13):        # Bathinda, Ludhiana, Sangrur — heavy
    base += random.uniform(15, 25)
elif district_id in (10, 11):        # Mansa, Moga — lighter
    base -= random.uniform(5, 15)
priority_score = min(100, max(0, base))
action = "ACT_NOW" if priority_score > 75 else \
         "MONITOR"  if priority_score >= 50 else \
         "HOLD"
recommended_units = random.uniform(2000, 15000) * (priority_score / 50)
```

(b) **The `reasoning` text is composed live at request time** in `/api/v1/stock/recommendations` from the real (seeded) supporting data:
- The top pest in that district from `pest_risk` (with its name, score, and level).
- The 3-month-ahead forecast demand index for the molecule × district from `forecasts` (HIGH / MEDIUM / LOW majority).
- The molecule's EU regulatory status and PAN HHP flag from `regulatory_status` and `active_ingredients`.

The result reads like genuine per-district intelligence — for example:
> "ACT NOW — Bathinda is in the top tier this horizon. Whitefly pressure SEVERE (10.0/10). forecast demand index HIGH. EU restricted — favour domestic placement."

**What's honest about this:** The numeric score itself does not yet come from a real optimisation. A production replacement would compute priority as a weighted blend of (forecast demand × pest pressure × ESG positioning × current inventory − transport cost). The current MVP has the right shape (with realistic per-district narratives) but the underlying score is illustrative.

### 4.6 Ask AgroIntel (Natural-Language Query)

**LLM used:** **Anthropic Claude Sonnet 4.5** (`claude-sonnet-4-5-20250929`) via the `emergentintegrations` library, authenticated by the Emergent Universal LLM key.

**Code:** `/app/backend/app/ask.py`. Endpoint: `POST /api/v1/ask`.

**How a question is processed:**

1. The user's question is sent to Claude Sonnet 4.5 with a fixed system prompt that lists six intents and the known Punjab districts, molecules and pests.
2. The model is asked to return **only a JSON object** of the form:
   ```json
   { "intent": "...", "params": { ... }, "explanation": "one short sentence" }
   ```
3. The backend parses that JSON (with fence-stripping and regex extraction for robustness). If parsing fails, the intent is forced to `"unknown"`.
4. The backend then runs a **pre-defined, parameterised MongoDB read query** corresponding to that intent. The LLM never composes a database query and the database is accessed only through these six fixed code paths.

**The six supported intents:**

| Intent | What the backend runs | Returns |
|---|---|---|
| `top_molecules_in_district` | Mongo aggregation on `consumption` grouped by `ai_id`, summed by `value_inr_lakh` or `volume_kl`, top-N | bar chart payload |
| `esg_check` | Calls the rules engine (§4.1) | ESG result card |
| `pest_risk_ranking` | Mongo aggregation on `pest_risk` grouped by `district_id`, max of `risk_score`, optionally filtered by `pest_id` | bar chart payload |
| `forecast_lookup` | Find on `forecasts` for the molecule (and optionally district), sorted by month | line chart payload |
| `molecule_recommendation` | Find on `molecule_recommendations` for the pest (and optionally crop), sorted by rank | ranked table |
| `unknown` | Returns a polite "try a different question" message | empty |

**Guardrails (real, in code):**

- The LLM never receives database credentials, never generates SQL/Mongo queries, and never writes data. Every database access path is hard-coded Python.
- The endpoint is **authentication-gated** (`Depends(get_current_user)`).
- All Mongo queries use `find()` and `aggregate()` only — never `update`, `delete` or `insert`.
- All inputs from the LLM (district name, molecule name, pest name) are looked up against the database via case-insensitive equality regex — no substitution into a query string.
- If the LLM is unreachable or returns malformed output, the endpoint returns 200 with `intent="unknown"` rather than crashing.

**Current reliability and limitations:**

- Intent classification is reliable for the example prompts listed in the UI ("Top 5 molecules in Bathinda by value", "Is Chlorpyrifos safe for EU export?", "Which districts have highest BPH risk next month?", "Forecast Imidacloprid demand in Ludhiana", "Recommend molecules for Whitefly on cotton"). These have been verified end-to-end.
- The model occasionally extracts a slightly different molecule/district name than the database has registered; in that case the lookup returns "not found" gracefully.
- The MVP does not support multi-turn conversation. Each question is independent.
- There is no rate limiting on this endpoint today.

---

## 5. API Reference

All endpoints are prefixed with `/api/v1`. All return JSON. Endpoints marked **auth** require `Authorization: Bearer <token>`.

### Health
- `GET /health` → `{ "status": "ok", "service": "agrointel", "time": "..." }`

### Auth
- `POST /auth/register` — body `{ email, password, full_name?, company? }`; creates an analyst account; returns `{ access_token, token_type, user }`.
- `POST /auth/login` — body `{ email, password }`; returns `{ access_token, token_type, user }`.
- `GET /auth/me` *(auth)* — returns the current user.

### Reference data
- `GET /districts` — list 13 districts.
- `GET /districts/{district_id}` — one district.
- `GET /crops` — list 15 crops.
- `GET /pests` — list 10 pests.

### Molecules
- `GET /molecules?category=&moa=&status=&search=` — list molecules, each decorated with an `eu_status` field for the catalog's ESG dot.
- `GET /molecules/{ai_id}` — molecule + products + regulatory_status + applicable_pests.
- `GET /molecules/{ai_id}/consumption` — `{ by_district: [...], by_crop: [...] }`, each sorted by value desc.
- `GET /molecules/{ai_id}/forecast?district_id=` — 12 months. Omit `district_id` for Punjab-wide aggregate (sums predicted, lower_ci, upper_ci across districts).
- `GET /products?ai_id=&search=` — product formulations.

### Consumption / Map
- `GET /consumption?district_id=&crop_id=&year=` — raw consumption rows.
- `GET /consumption/map?metric=value|volume` — per-district totals for the choropleth.
- `GET /districts/{district_id}/top-molecules?limit=10` — top molecules by value in that district.

### Forecasting / Risk
- `GET /forecast?ai_id=&district_id=&horizon_months=12` — forecast rows.
- `GET /pest-risk?district_id=&pest_id=&weeks=12` — pest risk rows.
- `GET /pest-risk/map?week=&pest_id=` — per-district peak risk for the map.

### ESG / Regulatory
- `GET /esg/rules` — the 8 rules.
- `GET /regulatory/{ai_id}` — regulatory status across IN / EU / US / JP.
- `GET /esg/score?ai_id=&market=EU|US|JP|IN` — runs the rules engine; returns `{ decision, score, rules_fired, regulatory_status, mrl_comparison, market, molecule }`.
- `POST /esg/log` *(auth)* — body `{ ai_id, target_market, decision, rules_fired }`; writes an audit row.
- `GET /esg/portfolio-audit?ai_ids=1,2,3&market=EU` — runs the rules engine across many molecules; returns `{ green, amber, red, pct_green, pct_amber, pct_red, items: [...] }`.

### Recommendations
- `GET /recommend/molecules?pest_id=&crop_id=&district_id=` — ranked molecule recommendations decorated with `ai_name`, `category`, `moa_class`.

### Stock
- `GET /stock/recommendations?ai_id=&horizon_weeks=12` — 12 districts ranked by `priority_score` desc, each with a **live-composed** per-district `reasoning` (see §4.5).
- `GET /stock/priority-map?ai_id=` — district priority lat/lng + action for a choropleth.

### Natural-language query
- `POST /ask` *(auth)* — body `{ question }`; returns `{ question, intent, params, query_explanation, answer, data, chart_type, x_key?, y_key? }`. See §4.6 for the safety model.

### Admin (admin role only)
- `GET /admin/counts` *(auth, admin)* — record counts per collection.
- `POST /admin/reseed` *(auth, admin)* — drops the seeded collections and rebuilds them; user accounts are preserved.

### Example response shapes

`GET /esg/score?ai_id=5&market=EU` →
```json
{
  "decision": "RED",
  "score": 15,
  "market": "EU",
  "rules_fired": [
    {"rule_code":"PAN_HHP","rule_name":"PAN Highly Hazardous Listing","severity":"AMBER", "description":"..."},
    {"rule_code":"EU_BANNED","rule_name":"EU Non-Approval","severity":"RED", "detail":"..."},
    {"rule_code":"MRL_EXCEEDED","rule_name":"MRL Risk","severity":"AMBER", "detail":"..."},
    {"rule_code":"INDIA_RESTRICTED","rule_name":"India Restricted","severity":"AMBER", "description":"..."}
  ],
  "regulatory_status": [ {"jurisdiction":"IN","status":"restricted","notes":"..."}, ... ],
  "mrl_comparison":   [ {"country_code":"EU","mrl_mg_per_kg":0.01,"crop_id":1}, ... ],
  "molecule": { "ai_id": 5, "ai_name": "Chlorpyrifos", "category": "Insecticide", ... }
}
```

---

## 6. Authentication & Security

- **Method:** email + password, hashed with **bcrypt** (`bcrypt.gensalt()`, default cost). On login the API returns a **24-hour JWT** signed `HS256` with the configured `JWT_SECRET`. The token carries `sub` (user id), `email`, `role`, `exp`, `iat`, `type="access"`.
- **Session handling:** stateless. The token is stored in `localStorage` on the client and sent on every API call as `Authorization: Bearer <token>`. There is no refresh-token flow in the MVP — the user re-logs in after 24 hours.
- **Roles:**
  - `admin` — sees collection counts and can reseed demo data.
  - `analyst` — full read access to all endpoints; can register, log in, run any check, log audit events.
- **Read-only constraint on the NL query:** The LLM never produces queries — it only returns an intent code and parameter values. The backend has six hard-coded Python functions, all of which use `find()` / `aggregate()` only. There is no surface that lets the LLM mutate or delete data.
- **CORS:** open to the configured `CORS_ORIGINS` env var (default `*`) with `allow_credentials=False`. Adequate for the demo with Bearer-token auth.
- **MongoDB index:** `users.email` is a unique index — duplicate registration returns 400.
- **Demo credentials are committed to `/app/backend/.env`** for reproducibility; this would be replaced with a secrets manager in production.

---

## 7. "Real vs Demo" Summary Table

| Component | Status | Notes |
|---|---|---|
| Districts (names, polygons, centroids) | **Real** | Names + approximate centroids hand-entered. Polygons derived from a public open-source GeoJSON, simplified to ~7.7 KB. |
| Crops, pests, molecule registry (names / CAS / MoA / WHO / PAN / Stockholm flags) | **Real** | Factual reference data. |
| Manufacturer + product names | **Real** | Branded formulations real. |
| Product prices (₹/litre) | **Demo (illustrative)** | Order-of-magnitude figures, not live MRP. |
| Consumption volumes & values | **Demo (procedurally generated)** | Bias factors reflect real Punjab patterns; numbers are not measured. |
| Forecasts | **Demo (procedurally generated)** | Deterministic seasonal pattern, not a trained model. ±20 % "CI" is a fixed band, not statistical. |
| Pest risk scores | **Demo (procedurally generated)** | Hot zones reflect real Punjab agronomy; numbers are not from surveillance. |
| Weather (daily / forecast) | **Placeholder** | Schema designed, not populated, not used. |
| Regulatory status (IN/EU/US/JP per molecule) | **Real positions, curated text** | The status flags reflect real-world regulatory practice. The free-text "notes" are summary phrasings written by the author. |
| MRL values | **Real ultra-low EU values, illustrative elsewhere** | Low EU values for Chlorpyrifos/Tricyclazole/Carbendazim reflect actual practice. Other markets are illustrative. |
| ESG rules engine | **Production-ready (rules engine)** | Deterministic, auditable, every decision is logged. Rules themselves correspond to real regulatory frameworks. |
| ESG portfolio audit | **Production-ready (rules engine)** | Runs the same engine over a set of molecules. |
| Molecule recommendations | **Curated** | Hand-ranked editorial content; not algorithmic today. |
| Stock priority score | **Demo (procedurally generated)** | Score itself is illustrative. The per-district reasoning is composed live from the underlying (illustrative) data. |
| Authentication | **Production-grade for the MVP** | Bcrypt + JWT. Add refresh tokens / SSO before scaling. |
| Map | **Real** | Real Punjab polygons, real district labels, real CARTO basemap. |
| Ask AgroIntel (NL query) | **Functional with limits** | Real LLM (Claude Sonnet 4.5) routes to six fixed read-only queries. Single-turn. No rate limiting. |
| Audit log | **Functional** | Every ESG check by a logged-in user is written to `esg_decision_log`. Admin view for this collection is on the backlog. |

---

## 8. Path to Production — How to Replace Demo Data With Real Data

The API contracts in §5 are stable. Almost everything the frontend needs is delivered as plain JSON shaped around the collections in §2. That means the demo can be swapped for live data **without rewriting any React code** — only the data layer and a couple of engines change.

### Data sources to plug in

| Dataset | Likely real source |
|---|---|
| Molecule registry, India status | **CIBRC** (Central Insecticides Board & Registration Committee) — registered pesticide list, banned/restricted notifications |
| EU regulatory status, MRLs | **EU Pesticides Database** (DG SANTE), **EFSA** for MRL updates |
| US regulatory status, tolerances | **US EPA** PPLS + CFR Title 40 tolerances |
| Japan MRLs | **Japan MHLW** "Positive List" for agricultural chemicals |
| WHO hazard classes, PAN HHP, Stockholm POPs | WHO Recommended Classification, PAN International HHP list, Stockholm Convention POPs annexes |
| Weather (history + forecast) | **IMD** (India Meteorological Department), **Open-Meteo**, **NASA POWER** |
| District consumption proxies | **data.gov.in** state agricultural input usage, **ICAR-NIPHM** reports, **AGMARKNET** for prices |
| Pest surveillance | **NCIPM / NPSS** (National Pest Surveillance System) — state weekly pest reports |
| Crop areas, sowing windows | **MoA&FW** state agricultural statistics |

### What changes in the backend

- The `seed_all()` script becomes a set of **ingestion jobs** (e.g., scheduled Celery / Airflow tasks) that write real records into the same Mongo collections.
- Field names and shapes stay the same — `value_inr_lakh`, `predicted_volume`, `risk_score`, etc.
- `esg.py` (the rules engine) does **not** need to change. It already operates on factual molecule flags and regulatory rows; once those are sourced live, the engine immediately reflects regulatory changes.

### What becomes a real ML model

| Today | Production replacement |
|---|---|
| Pre-computed forecasts (seasonal multiplier × random base) | A real forecasting model — e.g. **Prophet** or **SARIMAX** trained on historical district-month consumption + weather features; outputs to `fct_forecast` with statistically derived prediction intervals. |
| Pre-computed pest risk (hand-coded `bias_map`) | A real pest-risk model — degree-day accumulation per pest species + recent rainfall + humidity + historical surveillance counts, retrained weekly. Outputs to `fct_pest_risk`. |
| Curated molecule recommendations | A real ranking model — efficacy from ICAR field-trial data, ESG score from the rules engine, resistance pressure from regional MoA-rotation history, blended with a learned weight. |
| Random stock priority score with bias | A real optimisation — maximise expected revenue across districts under inventory + transport + ESG constraints. Could be done with linear programming for the first version. |

### What stays a rules engine

The **ESG & Regulatory engine stays a rules engine** in production too. Compliance must be 100 % explainable; auditors will not accept a probabilistic ESG score. The path forward is to expand the rule set (e.g. add Codex MRLs, country-specific notification lists, Section 24(c) labelling for the US) and to version the rules so a decision made on a given date can be re-evaluated against the rules in force at that date.
