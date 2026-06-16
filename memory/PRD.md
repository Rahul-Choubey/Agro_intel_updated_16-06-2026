# AgroIntel — Product Requirements Document

## Original Problem Statement
Build **AgroIntel** — a B2B market-intelligence platform for the Indian agrochemical (pesticide) industry, anchored on real district-level Punjab pesticide consumption data. Three core outputs:
1. **Demand & Stock Placement Intelligence** — forecast molecule demand per district + recommend stock priorities.
2. **Pest-to-Molecule Recommendation** — ESG-aware ranked molecule recommendations for forecasted pest outbreaks.
3. **ESG & Regulatory Pre-Check** — Green/Amber/Red compliance score with explainable rules for any molecule × export market.

Plus a "Ask AgroIntel" natural-language query feature, molecule catalog, and a dashboard map.

## Architecture (delivered)
- **Backend**: FastAPI on `/api/v1/*` with MongoDB (Motor async). 25+ endpoints. Idempotent seed on startup.
- **Frontend**: React (CRA) + react-router + TanStack Query + MapLibre (imperative + react-map-gl Markers) + Recharts + Phosphor icons + Tailwind. Dark "data terminal" theme (Acid Chartreuse #C4F135 primary).
- **Auth**: JWT Bearer (PyJWT + bcrypt). Two roles (`admin`, `analyst`).
- **LLM**: Claude Sonnet 4.5 via Emergent Universal LLM key. Intent-routed to safe read-only Mongo queries.
- **ESG engine**: 8-rule deterministic engine (`/app/backend/app/esg.py`).
- **Map**: Real Punjab district polygons (simplified to 3-decimal precision, 7.7 KB) with on-map district name labels.

## User Personas
- **Sales Head** (analyst) — wants per-district demand + stock placement priorities.
- **Regulatory Lead** (analyst) — runs ESG audits before pushing molecules to export markets.
- **Strategy Planner** (admin) — needs portfolio audits and oversight of demo data.

## What's been implemented — 2026-06-02
### Initial MVP
- Auth (register/login/me + roles), 35 active ingredients, 50 products, 13 districts, 15 crops, 10 pests, 8 ESG rules, 140 regulatory rows, 80 MRL rows.
- Six application views + chat panel — all functional.
- Backend: 26/26 tests passed in iteration_1.

### Polish round (same day)
- **Real Punjab GeoJSON**: replaced placeholder hex polygons with real district boundaries; on-map labels for each district.
- **Units fix**: Consumption values now consistently displayed in **₹ Crore** across Dashboard, District panel and Molecule Detail charts. Realistic Punjab total ≈ ₹3,528 Cr.
- **Stock reasoning is dynamic**: per-district reasoning now references the actual top pest pressure (e.g., "Whitefly SEVERE 10.0/10"), forecast demand index (HIGH / MEDIUM / LOW) and ESG positioning per molecule × jurisdiction. No more templated copy.
- Frontend testid coverage tightened (`tab-overview` etc, `ask-answer`).

## Verified end-to-end flows
- Login → Dashboard → click district → slide-in panel ✅
- Chlorpyrifos → EU ESG: **RED, 15/100** (PAN_HHP, EU_BANNED, MRL_EXCEEDED, INDIA_RESTRICTED) ✅
- Pymetrozine → EU ESG: **GREEN, 100/100** (no rules fired) ✅
- Portfolio audit (5 molecules): donut + items table ✅
- Ask AgroIntel: "Top 5 in Bathinda", "BPH highest-risk districts", "Is Chlorpyrifos EU-safe?" all working via Claude Sonnet 4.5 intent routing ✅
- Molecule detail tabs: Overview / Consumption (₹ Cr) / Regulatory (IN/EU/US/JP color-coded) / Forecast (line + CI band) / Products / Pests ✅
- Stock placement: per-district reasoning grounded in real pest + demand data ✅

## Backlog (P1 / P2)
- Persist ESG audit log table view for admins (rows already logged in `esg_decision_log`).
- Stream Ask AgroIntel responses (SSE) for faster TTFB.
- Multi-state expansion (Haryana / Maharashtra / Telangana).
- Watchlists / saved portfolios per user.
- Weather-driven pest risk recompute.
- Weekly email digest of stock-priority changes.

## Demo flow (working end-to-end)
1. Log in as `analyst@agrointel.in / Analyst@123`.
2. Dashboard map renders all 12 Punjab districts with names; toggle Pest Risk → Sangrur / Ludhiana / Jalandhar light up SEVERE.
3. Click Bathinda → slide-in panel: top molecules + Whitefly/PBW/Jassids SEVERE.
4. `/molecules` → click Chlorpyrifos → Regulatory tab shows EU: banned (red).
5. `/esg` → Chlorpyrifos × EU → RED, score 15/100, 4 rules fired. Portfolio audit on 5 molecules → donut 60/20/20.
6. `/pest-intelligence` → BPH → Pymetrozine top pick (ESG-safe rotation).
7. `/stock` → Imidacloprid → unique reasoning per district referencing real pest + forecast.
8. "Ask AgroIntel" → "Top 5 molecules in Bathinda by value" → table answer.

---

## Re-import / Setup Log — 2026-06-15
- Re-imported full codebase from `Agro_intel-main.zip` into `/app` (backend `app/` modules, full `frontend/src`, configs).
- Configured `/app/backend/.env`: added `JWT_SECRET`, `EMERGENT_LLM_KEY=sk-emergent-...`, ADMIN/ANALYST credentials. Kept protected MONGO_URL/DB_NAME.
- Installed backend deps (emergentintegrations 0.2.0 + all) and added missing frontend deps: `@phosphor-icons/react`, `maplibre-gl`, `react-map-gl`.
- Services healthy; DB auto-seeded (districts=13, AI=35, products=50, pests=10, users=2). Login + Ask AgroIntel (Claude) verified.
- **Testing: 100% pass** (26/26 backend pytest; all frontend flows). Only cosmetic console warnings (option<span> hydration, recharts initial size) — non-blocking.
- Status: **App running exactly as originally built. Awaiting user go-ahead before new features.**

---

## Feature: Real Model Integration + Live Weather Pest-Risk — 2026-06-15
**Ingested** `data/agrointel_results.json` (validated DPPQS/ICAR demand model) into MongoDB on startup (idempotent): `model_validation`, `model_punjab_forecast`, `model_district_estimates` (21), `model_molecule_estimates` (Fazilka/Bathinda/Sangrur), `model_seasonal_profile` (3).

**New backend endpoints** (`/api/v1`): `/model/forecast`, `/model/validation`, `/model/districts(?pesticide_type=)`, `/model/districts/{name}`, `/model/molecules/{name}`, `/model/seasonal/{name}`, `/model/counts`; live weather: `/live/pest-risk`, `/live/pest-risk/map`, `/live/pest-risk/{name}`, `/live/weather/{name}`.

**Live weather**: Open-Meteo (server-side, no key), 6h in-memory cache, concurrent fetch. Pest-risk = disease-triangle rules engine (temp≤4 + humidity≤3 + month≤2 + soil-moisture≤1, cap 10) for BPH/Whitefly/Pink Bollworm/YSB/Aphids.

**Ask AgroIntel**: rewritten intents A–H (district_targeting, district_forecast, punjab_forecast, top_molecules, top_districts, seasonal_timing, pest_risk live, esg_check) + molecule_recommendation + honest `unknown`. LLM classifies only; numbers are deterministic (no fabrication). Honesty labels enforced: estimated·DPPQS / validated ~4% / crop-calendar pattern / live weather signal.

**Frontend**: Pest Intelligence page now live (21-district selector, weather readout, per-pest live cards); Dashboard "Pest Risk" map uses `/live/pest-risk/map`; Settings has a validated-forecast trust card; Ask panel chips + honesty footnote updated.

**Testing**: iteration_3 = 100% (50/50 backend pytest, all UI flows). Out-of-scope/uncovered-district queries return honest "I don't have that data" with NO fabricated numbers. Only non-blocking item: Carto basemap tiles fail in preview iframe (worker postMessage) — data polygon layer renders fine; pre-existing/environmental.

---

## Feature: Corrected Model Re-ingest + Agronomic Reasoning — 2026-06-16
**Re-ingested** `data/agrointel_complete.json` (replaces earlier file; model collections CLEAR+RELOAD on every startup so corrected numbers always win). Corrected district totals now served: Fazilka 614.9 MT, Bathinda 563.1, Mansa 380.4 (dominant_group=Fibre). New validation shape: major states ~8.4% median error (high confidence, incl. Punjab), small states ~18.8% (low confidence). Molecule/seasonal coverage expanded to 6 districts (Fazilka, Bathinda, Mansa, Sangrur, Muktsar, Ludhiana).

**New backend endpoints**: `/model/combination`, `/model/molecule-ranking?category=general|sucking|chewing`, `/model/calibration`, `/model/other-forecasts`. `/model/forecast` returns new validation shape. Pest engine (`weather.py`) now data-driven via `build_pest_rules()` from JSON `pest_risk_rules`.

**Ask AgroIntel new intents**: A `combination_targeting` (FLAGSHIP — Chlorantraniliprole+Thiamethoxam: both IRAC modes of action, why combined = complementary spectrum + resistance management, ranked districts, seasonal window, active pests; honest fallback for other combos) and B `molecule_recommendation` (general/sucking/chewing). Updated honesty labels: validated ~8% / estimated DPPQS / agronomic decision-support (IRAC+CIBRC, not sales) / crop-calendar pattern / live weather.

**Frontend**: Ask chips lead with the combination question; Settings model card updated to major/small-state error tiers + agronomic honesty note.

**Testing**: iteration_4 = 100% (65/65 backend pytest + all UI flows). No fabricated numbers for uncovered combos/districts. Only non-blocker: Carto basemap tiles in preview iframe (env worker constraint) — data polygon layer renders fine.
