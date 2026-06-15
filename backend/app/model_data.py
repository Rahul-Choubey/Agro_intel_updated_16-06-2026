"""Real model-output ingestion for AgroIntel.

Loads `data/agrointel_results.json` (precomputed by the validated demand-forecast
model built on official DPPQS + ICAR + district crop data) into MongoDB on startup.

Collections created (all idempotent):
- model_validation         : single doc — backtest accuracy proof (per-state predicted vs actual)
- model_punjab_forecast    : single doc — Punjab annual demand forecast (validated, ~4% state-level error)
- model_district_estimates : 21 docs   — per-district ESTIMATED MT (state total distributed by crop area x ICAR dose)
- model_molecule_estimates : N docs    — ranked molecule ESTIMATES for the districts the model covers
- model_seasonal_profile   : N docs    — crop-calendar monthly PATTERN per district

IMPORTANT honesty framing used everywhere downstream:
- State forecast    -> "validated forecast" (~4% median error)
- District/molecule -> "estimated · modeled from official DPPQS data" (NEVER "actual"/"measured")
- Seasonal timing   -> "typical crop-calendar pattern" (not a learned monthly forecast)
"""
import json
import logging
from pathlib import Path

logger = logging.getLogger("agrointel.model")

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "agrointel_results.json"

MODEL_COLLECTIONS = [
    "model_validation",
    "model_punjab_forecast",
    "model_district_estimates",
    "model_molecule_estimates",
    "model_seasonal_profile",
]

# ---- 21 Punjab district coordinates (lat, lng) keyed by canonical model name ----
DISTRICT_COORDS = {
    "FAZILKA": (30.40, 74.03),
    "BATHINDA": (30.21, 74.95),
    "SANGRUR": (30.25, 75.84),
    "LUDHIANA": (30.90, 75.85),
    "PATIALA": (30.34, 76.39),
    "MUKTSAR": (30.47, 74.52),
    "MANSA": (29.99, 75.39),
    "AMRITSAR": (31.63, 74.87),
    "GURDASPUR": (32.04, 75.41),
    "TARN TARAN": (31.45, 74.93),
    "JALANDHAR": (31.33, 75.58),
    "MOGA": (30.82, 75.17),
    "FIROZEPUR": (30.92, 74.61),
    "HOSHIARPUR": (31.53, 75.91),
    "KAPURTHALA": (31.38, 75.38),
    "FARIDKOT": (30.67, 74.76),
    "BARNALA": (30.38, 75.55),
    "FATEHGARH SAHIB": (30.65, 76.39),
    "SHAHID BHAGAT SINGH NAGAR": (31.13, 76.12),
    "RUPNAGAR": (30.97, 76.53),
    "PATHANKOT": (32.27, 75.65),
}

# Map the legacy 12-polygon district_ids (from the frontend geojson) to model district names.
GEOJSON_DISTRICT_TO_MODEL = {
    2: "AMRITSAR",
    3: "BATHINDA",
    4: "FIROZEPUR",   # geojson "Ferozepur"
    5: "GURDASPUR",
    6: "HOSHIARPUR",
    7: "JALANDHAR",
    8: "KAPURTHALA",
    9: "LUDHIANA",
    10: "MANSA",
    11: "MOGA",
    12: "PATIALA",
    13: "SANGRUR",
}

# Common alias spellings -> canonical model key
_ALIASES = {
    "FEROZEPUR": "FIROZEPUR",
    "FEROZPUR": "FIROZEPUR",
    "FIROZPUR": "FIROZEPUR",
    "SRI MUKTSAR SAHIB": "MUKTSAR",
    "MUKTSAR SAHIB": "MUKTSAR",
    "ROPAR": "RUPNAGAR",
    "ROOPNAGAR": "RUPNAGAR",
    "NAWANSHAHR": "SHAHID BHAGAT SINGH NAGAR",
    "SBS NAGAR": "SHAHID BHAGAT SINGH NAGAR",
    "NAWANSHAHAR": "SHAHID BHAGAT SINGH NAGAR",
    "TARNTARAN": "TARN TARAN",
    "FATEHGARH": "FATEHGARH SAHIB",
}


def normalize_district(name):
    """Return the canonical model district key for a free-text name, or None."""
    if not name:
        return None
    key = " ".join(str(name).strip().upper().split())
    if key in DISTRICT_COORDS:
        return key
    if key in _ALIASES:
        return _ALIASES[key]
    # try removing common suffixes / partial contains
    for canon in DISTRICT_COORDS:
        if key == canon or key in canon or canon in key:
            return canon
    return None


def title_district(canon_key):
    """Human-friendly title-cased district name."""
    special = {
        "SHAHID BHAGAT SINGH NAGAR": "Shahid Bhagat Singh Nagar",
        "TARN TARAN": "Tarn Taran",
        "FATEHGARH SAHIB": "Fatehgarh Sahib",
        "FIROZEPUR": "Firozepur",
    }
    return special.get(canon_key, canon_key.title())


def load_results():
    with open(DATA_FILE, "r") as f:
        return json.load(f)


async def seed_model_data(db, force: bool = False):
    """Ingest the model JSON into MongoDB. Idempotent unless force=True."""
    if force:
        for c in MODEL_COLLECTIONS:
            await db[c].drop()

    data = load_results()

    # 1. Validation (single doc)
    if await db.model_validation.count_documents({}) == 0:
        await db.model_validation.insert_one({"_key": "punjab_model", **data["validation"]})

    # 2. Punjab forecast (single doc)
    if await db.model_punjab_forecast.count_documents({}) == 0:
        await db.model_punjab_forecast.insert_one({"_key": "punjab", **data["punjab_forecast"]})

    # 3. District estimates (21 docs)
    if await db.model_district_estimates.count_documents({}) == 0:
        docs = []
        for name, est in data["district_estimates"].items():
            docs.append({
                "district": name,
                "district_title": title_district(name),
                "estimated_mt": est.get("estimated_mt"),
                "share_pct": est.get("share_pct"),
                "by_type_mt": est.get("by_type_mt", {}),
                "top_crop_driver": est.get("top_crop_driver"),
            })
        await db.model_district_estimates.insert_many(docs)

    # 4. Molecule estimates (per covered district)
    if await db.model_molecule_estimates.count_documents({}) == 0:
        docs = []
        for name, molecules in data["molecule_estimates"].items():
            docs.append({
                "district": name,
                "district_title": title_district(name),
                "molecules": molecules,
            })
        await db.model_molecule_estimates.insert_many(docs)

    # 5. Seasonal profile (per covered district)
    if await db.model_seasonal_profile.count_documents({}) == 0:
        docs = []
        for name, monthly in data["seasonal_profile"].items():
            docs.append({
                "district": name,
                "district_title": title_district(name),
                "monthly": monthly,
            })
        await db.model_seasonal_profile.insert_many(docs)

    logger.info("Model data seeded (validation, punjab_forecast, district/molecule/seasonal estimates).")


async def get_model_counts(db) -> dict:
    out = {}
    for c in MODEL_COLLECTIONS:
        out[c] = await db[c].count_documents({})
    return out
