"""Real model-output ingestion for AgroIntel.

Loads `data/agrointel_complete.json` (precomputed by the validated demand + agronomic
reasoning model: official DPPQS statistics, calibrated crop intensities, CIBRC label
claims + IRAC resistance classification) into MongoDB on startup.

The model collections are CLEARED and RELOADED on every startup so corrected numbers
always replace any earlier values (the JSON file is the single source of truth).

Collections:
- model_validation          : forecast_validation (major vs small state error tiers)
- model_punjab_forecast     : Punjab 2025-26 demand forecast (major / high confidence)
- model_other_forecasts     : other state forecasts (Haryana / UP / Maharashtra / Gujarat)
- model_calibrated          : calibrated crop-group intensities (DPPQS-derived)
- model_district_estimates  : 21 Punjab districts — estimated_mt, share_pct, dominant_group, by_type_mt
- model_molecule_estimates  : ranked molecule estimates for covered districts
- model_seasonal_profile    : crop-calendar monthly pattern per covered district
- model_agronomic           : agronomic reasoning (combination_example + molecule rankings)
- model_pest_rules          : live-weather pest-risk rules

Honesty framing used downstream:
- State forecast    -> "validated forecast" (~8% median error on MAJOR states incl. Punjab); small states low-confidence
- District/molecule -> "estimated · modeled from official DPPQS data"
- Combination recs  -> "agronomic decision-support" (IRAC modes of action + CIBRC label claims, NOT historical sales)
- Seasonal timing   -> "typical crop-calendar pattern, not a learned monthly forecast"
- Pest risk         -> live-weather signal
"""
import json
import logging
from pathlib import Path

logger = logging.getLogger("agrointel.model")

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "agrointel_complete.json"

FORECAST_YEAR = "2025-26"

MODEL_COLLECTIONS = [
    "model_validation",
    "model_punjab_forecast",
    "model_other_forecasts",
    "model_calibrated",
    "model_district_estimates",
    "model_molecule_estimates",
    "model_seasonal_profile",
    "model_agronomic",
    "model_pest_rules",
]

# Districts covered by molecule-level / seasonal estimates in this file
MOLECULE_COVERED = ["FAZILKA", "BATHINDA", "MANSA", "SANGRUR", "MUKTSAR", "LUDHIANA"]

# ---- 21 Punjab district coordinates (lat, lng) keyed by canonical model name ----
DISTRICT_COORDS = {
    "FAZILKA": (30.40, 74.03),
    "BATHINDA": (30.21, 74.95),
    "SANGRUR": (30.25, 75.84),
    "LUDHIANA": (30.90, 75.85),
    "PATIALA": (30.34, 76.39),
    "MUKTSAR": (30.47, 74.52),
    "MANSA": (29.98, 75.40),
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

# Map the legacy 12-polygon district_ids (frontend geojson) to model district names.
GEOJSON_DISTRICT_TO_MODEL = {
    2: "AMRITSAR", 3: "BATHINDA", 4: "FIROZEPUR", 5: "GURDASPUR", 6: "HOSHIARPUR",
    7: "JALANDHAR", 8: "KAPURTHALA", 9: "LUDHIANA", 10: "MANSA", 11: "MOGA",
    12: "PATIALA", 13: "SANGRUR",
}

_ALIASES = {
    "FEROZEPUR": "FIROZEPUR", "FEROZPUR": "FIROZEPUR", "FIROZPUR": "FIROZEPUR",
    "SRI MUKTSAR SAHIB": "MUKTSAR", "MUKTSAR SAHIB": "MUKTSAR",
    "ROPAR": "RUPNAGAR", "ROOPNAGAR": "RUPNAGAR",
    "NAWANSHAHR": "SHAHID BHAGAT SINGH NAGAR", "SBS NAGAR": "SHAHID BHAGAT SINGH NAGAR",
    "NAWANSHAHAR": "SHAHID BHAGAT SINGH NAGAR",
    "TARNTARAN": "TARN TARAN", "FATEHGARH": "FATEHGARH SAHIB",
}

# Humidity / soil-moisture dimensions for the pest engine (the JSON supplies temp + months).
_HUMIDITY_DEFAULTS = {
    "Brown Plant Hopper": ({"type": "min", "value": 80}, True),
    "Whitefly": ({"type": "range", "value": (50, 75)}, False),
    "Pink Bollworm": ({"type": "min", "value": 60}, False),
    "Yellow Stem Borer": ({"type": "min", "value": 75}, True),
    "Aphids": ({"type": "min", "value": 60}, False),
}


def normalize_district(name):
    if not name:
        return None
    key = " ".join(str(name).strip().upper().split())
    if key in DISTRICT_COORDS:
        return key
    if key in _ALIASES:
        return _ALIASES[key]
    for canon in DISTRICT_COORDS:
        if key == canon or key in canon or canon in key:
            return canon
    return None


def title_district(canon_key):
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


def build_pest_rules():
    """Merge JSON pest rules (temp range, months, molecules, crops) with humidity/moisture dims."""
    data = load_results()
    rules = (data.get("pest_risk_rules") or {}).get("pests", {})
    out = []
    for pest, r in rules.items():
        hum, moist = _HUMIDITY_DEFAULTS.get(pest, ({"type": "min", "value": 60}, False))
        tr = r.get("temp_range", [20, 35])
        out.append({
            "pest": pest,
            "crops": r.get("crops", []),
            "molecules": r.get("molecules", []),
            "temp_ideal": (tr[0], tr[1]),
            "humidity": hum,
            "months": r.get("months", []),
            "moisture_loving": moist,
        })
    return out


async def seed_model_data(db, force: bool = True):
    """Clear + reload model collections from the JSON (idempotent; always replaces old values)."""
    for c in MODEL_COLLECTIONS:
        await db[c].drop()

    data = load_results()

    # Validation (forecast_validation)
    await db.model_validation.insert_one({"_key": "punjab_model", **data["forecast_validation"]})

    # Punjab forecast
    await db.model_punjab_forecast.insert_one({
        "_key": "punjab", "forecast_year": FORECAST_YEAR, **data["punjab_forecast"],
    })

    # Other state forecasts
    if data.get("other_state_forecasts"):
        await db.model_other_forecasts.insert_many(
            [{"_key": s, **v} for s, v in data["other_state_forecasts"].items()]
        )

    # Calibrated intensities
    await db.model_calibrated.insert_one({"_key": "calibration", **data["calibrated_intensities"]})

    # District estimates (21)
    await db.model_district_estimates.insert_many([
        {
            "district": name,
            "district_title": title_district(name),
            "estimated_mt": est.get("estimated_mt"),
            "share_pct": est.get("share_pct"),
            "dominant_group": est.get("dominant_group"),
            "by_type_mt": est.get("by_type_mt", {}),
        }
        for name, est in data["district_estimates"].items()
    ])

    # Molecule estimates
    await db.model_molecule_estimates.insert_many([
        {"district": name, "district_title": title_district(name), "molecules": mols}
        for name, mols in data["molecule_estimates"].items()
    ])

    # Seasonal profile
    await db.model_seasonal_profile.insert_many([
        {"district": name, "district_title": title_district(name), "monthly": monthly}
        for name, monthly in data["seasonal_profile"].items()
    ])

    # Agronomic reasoning (single doc)
    await db.model_agronomic.insert_one({"_key": "agronomic", **data["agronomic_reasoning"]})

    # Pest rules (single doc)
    await db.model_pest_rules.insert_one({"_key": "pest_rules", **data["pest_risk_rules"]})

    logger.info("Model data (re)loaded from %s — corrected numbers in place.", DATA_FILE.name)


async def get_model_counts(db) -> dict:
    out = {}
    for c in MODEL_COLLECTIONS:
        out[c] = await db[c].count_documents({})
    return out
