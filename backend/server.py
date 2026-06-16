"""AgroIntel — FastAPI backend.

All routes prefixed with /api (so they pass kube ingress) and grouped under /api/v1.
"""
from dotenv import load_dotenv
from pathlib import Path
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

import os
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional, List, Any

from fastapi import FastAPI, APIRouter, HTTPException, Depends, Query
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, EmailStr, Field

from app.auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, require_admin,
)
from app.esg import evaluate_esg
from app.seed import seed_all, get_counts
from app.ask import classify_intent, execute_intent
from app.model_data import (
    seed_model_data, get_model_counts, normalize_district, title_district,
    DISTRICT_COORDS, GEOJSON_DISTRICT_TO_MODEL,
)
from app.weather import (
    get_all_pest_risk, get_district_pest_risk, get_district_weather,
)

# ---------- Logging ----------
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("agrointel")

# ---------- App ----------
app = FastAPI(title="AgroIntel API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_credentials=False,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Mongo ----------
mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]
app.state.db = db


@app.on_event("startup")
async def on_startup():
    logger.info("AgroIntel starting — seeding database if empty...")
    await seed_all(db, force=False)
    await seed_model_data(db, force=False)
    logger.info("Seed complete.")


@app.on_event("shutdown")
async def on_shutdown():
    client.close()


api = APIRouter(prefix="/api")
v1 = APIRouter(prefix="/v1")


# ---------- Health ----------
@v1.get("/health")
async def health():
    return {"status": "ok", "service": "agrointel", "time": datetime.now(timezone.utc).isoformat()}


# ============= AUTH =============
class RegisterBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: Optional[str] = None
    company: Optional[str] = None


class LoginBody(BaseModel):
    email: EmailStr
    password: str


def _safe_user(u: dict) -> dict:
    return {
        "id": u["id"],
        "email": u["email"],
        "full_name": u.get("full_name"),
        "role": u.get("role", "analyst"),
        "company": u.get("company"),
    }


@v1.post("/auth/register")
async def register(body: RegisterBody):
    email = body.email.lower()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = {
        "id": str(uuid.uuid4()),
        "email": email,
        "hashed_password": hash_password(body.password),
        "full_name": body.full_name or email.split("@")[0],
        "role": "analyst",
        "company": body.company,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.users.insert_one(user)
    token = create_access_token(user["id"], user["email"], user["role"])
    return {"access_token": token, "token_type": "bearer", "user": _safe_user(user)}


@v1.post("/auth/login")
async def login(body: LoginBody):
    email = body.email.lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(body.password, user.get("hashed_password", "")):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_access_token(user["id"], user["email"], user.get("role", "analyst"))
    return {"access_token": token, "token_type": "bearer", "user": _safe_user(user)}


@v1.get("/auth/me")
async def me(user: dict = Depends(get_current_user)):
    return _safe_user(user)


# ============= REFERENCE DATA =============
@v1.get("/districts")
async def list_districts():
    rows = await db.districts.find({}, {"_id": 0}).sort("district_id", 1).to_list(50)
    return rows


@v1.get("/districts/{district_id}")
async def get_district(district_id: int):
    d = await db.districts.find_one({"district_id": district_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "District not found")
    return d


@v1.get("/crops")
async def list_crops():
    return await db.crops.find({}, {"_id": 0}).sort("crop_id", 1).to_list(50)


@v1.get("/pests")
async def list_pests():
    return await db.pests.find({}, {"_id": 0}).sort("pest_id", 1).to_list(50)


# ============= MOLECULES =============
@v1.get("/molecules")
async def list_molecules(
    category: Optional[str] = None,
    moa: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
):
    q: dict = {}
    if category:
        q["category"] = category
    if moa:
        q["moa_class"] = {"$regex": moa, "$options": "i"}
    if status:
        q["india_status"] = status
    if search:
        q["ai_name"] = {"$regex": search, "$options": "i"}
    rows = await db.active_ingredients.find(q, {"_id": 0}).sort("ai_id", 1).to_list(200)
    # Decorate with EU status (for ESG dot)
    ai_ids = [r["ai_id"] for r in rows]
    eu_rows = await db.regulatory_status.find(
        {"ai_id": {"$in": ai_ids}, "jurisdiction": "EU"}, {"_id": 0}
    ).to_list(500)
    eu_map = {r["ai_id"]: r["status"] for r in eu_rows}
    for r in rows:
        r["eu_status"] = eu_map.get(r["ai_id"], "unknown")
    return rows


@v1.get("/molecules/{ai_id}")
async def get_molecule(ai_id: int):
    ai = await db.active_ingredients.find_one({"ai_id": ai_id}, {"_id": 0})
    if not ai:
        raise HTTPException(404, "Molecule not found")
    products = await db.products.find({"ai_id": ai_id}, {"_id": 0}).to_list(50)
    reg = await db.regulatory_status.find({"ai_id": ai_id}, {"_id": 0}).to_list(20)
    # Applicable pests = pests for which this AI appears in molecule_recommendations
    recs = await db.molecule_recommendations.find({"ai_id": ai_id}, {"_id": 0}).to_list(50)
    pest_ids = list({r["pest_id"] for r in recs})
    pests = await db.pests.find({"pest_id": {"$in": pest_ids}}, {"_id": 0}).to_list(20) if pest_ids else []
    return {"molecule": ai, "products": products, "regulatory_status": reg, "applicable_pests": pests}


@v1.get("/molecules/{ai_id}/consumption")
async def molecule_consumption(ai_id: int):
    rows = await db.consumption.find({"ai_id": ai_id, "district_id": {"$ne": 1}}, {"_id": 0}).to_list(2000)
    # group by district & by crop
    districts = await db.districts.find({}, {"_id": 0}).to_list(50)
    d_map = {d["district_id"]: d["district_name"] for d in districts}
    crops = await db.crops.find({}, {"_id": 0}).to_list(50)
    c_map = {c["crop_id"]: c["crop_name"] for c in crops}
    by_district: dict = {}
    by_crop: dict = {}
    for r in rows:
        by_district.setdefault(r["district_id"], 0)
        by_district[r["district_id"]] += r["value_inr_lakh"]
        by_crop.setdefault(r["crop_id"], 0)
        by_crop[r["crop_id"]] += r["value_inr_lakh"]
    out_d = sorted(
        [{"district": d_map.get(k), "value": round(v, 2)} for k, v in by_district.items()],
        key=lambda x: x["value"], reverse=True,
    )
    out_c = sorted(
        [{"crop": c_map.get(k), "value": round(v, 2)} for k, v in by_crop.items()],
        key=lambda x: x["value"], reverse=True,
    )
    return {"by_district": out_d, "by_crop": out_c}


@v1.get("/molecules/{ai_id}/forecast")
async def molecule_forecast(ai_id: int, district_id: Optional[int] = None):
    q: dict = {"ai_id": ai_id}
    if district_id:
        q["district_id"] = district_id
    rows = await db.forecasts.find(q, {"_id": 0}).sort("target_month", 1).to_list(500)
    if not district_id:
        # Aggregate across districts per month
        from collections import defaultdict
        agg_p = defaultdict(float)
        agg_l = defaultdict(float)
        agg_u = defaultdict(float)
        for r in rows:
            agg_p[r["target_month"]] += r["predicted_volume"]
            agg_l[r["target_month"]] += r["lower_ci"]
            agg_u[r["target_month"]] += r["upper_ci"]
        out = [
            {"target_month": k, "predicted_volume": round(agg_p[k], 3),
             "lower_ci": round(agg_l[k], 3), "upper_ci": round(agg_u[k], 3)}
            for k in sorted(agg_p.keys())
        ]
        return out
    return rows


@v1.get("/products")
async def list_products(ai_id: Optional[int] = None, search: Optional[str] = None):
    q: dict = {}
    if ai_id:
        q["ai_id"] = ai_id
    if search:
        q["product_name"] = {"$regex": search, "$options": "i"}
    return await db.products.find(q, {"_id": 0}).sort("product_id", 1).to_list(200)


# ============= CONSUMPTION / MAP =============
@v1.get("/consumption")
async def list_consumption(
    district_id: Optional[int] = None,
    crop_id: Optional[int] = None,
    year: Optional[int] = None,
):
    q: dict = {}
    if district_id:
        q["district_id"] = district_id
    if crop_id:
        q["crop_id"] = crop_id
    if year:
        q["year"] = year
    return await db.consumption.find(q, {"_id": 0}).to_list(5000)


@v1.get("/consumption/map")
async def consumption_map(metric: str = "value"):
    field = "value_inr_lakh" if metric == "value" else "volume_kl"
    pipeline = [
        {"$match": {"district_id": {"$ne": 1}}},
        {"$group": {"_id": "$district_id", "total": {"$sum": f"${field}"}}},
    ]
    agg = await db.consumption.aggregate(pipeline).to_list(50)
    districts = await db.districts.find({}, {"_id": 0}).to_list(50)
    d_map = {d["district_id"]: d for d in districts}
    out = []
    for a in agg:
        d = d_map.get(a["_id"])
        if not d:
            continue
        out.append({
            "district_id": a["_id"],
            "district_name": d["district_name"],
            "lat": d["centroid_lat"],
            "lng": d["centroid_lng"],
            "value": round(a["total"], 2),
        })
    return out


@v1.get("/districts/{district_id}/top-molecules")
async def district_top_molecules(district_id: int, limit: int = 10):
    pipeline = [
        {"$match": {"district_id": district_id}},
        {"$group": {"_id": "$ai_id", "total_value": {"$sum": "$value_inr_lakh"}, "total_volume": {"$sum": "$volume_kl"}}},
        {"$sort": {"total_value": -1}},
        {"$limit": limit},
    ]
    agg = await db.consumption.aggregate(pipeline).to_list(limit)
    ais = await db.active_ingredients.find({"ai_id": {"$in": [a["_id"] for a in agg]}}, {"_id": 0}).to_list(50)
    name_map = {a["ai_id"]: a for a in ais}
    out = []
    for a in agg:
        ai = name_map.get(a["_id"])
        if not ai:
            continue
        out.append({
            "ai_id": a["_id"],
            "ai_name": ai["ai_name"],
            "category": ai["category"],
            "total_value": round(a["total_value"], 2),
            "total_volume": round(a["total_volume"], 3),
        })
    return out


# ============= FORECASTING =============
@v1.get("/forecast")
async def forecast(
    ai_id: Optional[int] = None,
    district_id: Optional[int] = None,
    horizon_months: int = 12,
):
    q: dict = {}
    if ai_id:
        q["ai_id"] = ai_id
    if district_id:
        q["district_id"] = district_id
    rows = await db.forecasts.find(q, {"_id": 0}).sort("target_month", 1).to_list(2000)
    return rows[: horizon_months * 12]  # generous cap


@v1.get("/pest-risk")
async def pest_risk(
    district_id: Optional[int] = None,
    pest_id: Optional[int] = None,
    weeks: int = 12,
):
    q: dict = {}
    if district_id:
        q["district_id"] = district_id
    if pest_id:
        q["pest_id"] = pest_id
    rows = await db.pest_risk.find(q, {"_id": 0}).sort("week_start", 1).to_list(2000)
    return rows[: weeks * 20]


@v1.get("/pest-risk/map")
async def pest_risk_map(week: Optional[str] = None, pest_id: Optional[int] = None):
    """Max pest risk per district for a given week (or earliest week if not provided)."""
    match: dict = {}
    if pest_id:
        match["pest_id"] = pest_id
    if week:
        match["week_start"] = week
    pipeline = [
        {"$match": match},
        {"$group": {"_id": "$district_id", "max_risk": {"$max": "$risk_score"}}},
    ]
    agg = await db.pest_risk.aggregate(pipeline).to_list(50)
    districts = await db.districts.find({}, {"_id": 0}).to_list(50)
    d_map = {d["district_id"]: d for d in districts}
    out = []
    for a in agg:
        d = d_map.get(a["_id"])
        if not d:
            continue
        score = a["max_risk"]
        level = "LOW" if score < 3 else ("MODERATE" if score < 5 else ("HIGH" if score < 7.5 else "SEVERE"))
        out.append({
            "district_id": a["_id"],
            "district_name": d["district_name"],
            "lat": d["centroid_lat"],
            "lng": d["centroid_lng"],
            "risk_score": round(score, 2),
            "risk_level": level,
        })
    return out


# ============= ESG / REGULATORY =============
@v1.get("/esg/rules")
async def esg_rules():
    return await db.esg_rules.find({}, {"_id": 0}).sort("rule_id", 1).to_list(50)


@v1.get("/regulatory/{ai_id}")
async def regulatory(ai_id: int):
    return await db.regulatory_status.find({"ai_id": ai_id}, {"_id": 0}).to_list(20)


@v1.get("/esg/score")
async def esg_score(ai_id: int, market: str = "EU"):
    ai = await db.active_ingredients.find_one({"ai_id": ai_id}, {"_id": 0})
    if not ai:
        raise HTTPException(404, "Molecule not found")
    rules = await db.esg_rules.find({}, {"_id": 0}).sort("rule_id", 1).to_list(50)
    reg = await db.regulatory_status.find({"ai_id": ai_id}, {"_id": 0}).to_list(20)
    mrls = await db.mrl.find({"ai_id": ai_id}, {"_id": 0}).to_list(50)
    result = evaluate_esg(ai, rules, reg, mrls, market)
    result["molecule"] = ai
    return result


class EsgLogBody(BaseModel):
    ai_id: int
    target_market: str
    decision: str
    rules_fired: List[Any] = []


@v1.post("/esg/log")
async def esg_log(body: EsgLogBody, user: dict = Depends(get_current_user)):
    await db.esg_decision_log.insert_one({
        "id": str(uuid.uuid4()),
        "user_id": user["id"],
        "ai_id": body.ai_id,
        "target_market": body.target_market,
        "decision": body.decision,
        "rules_fired": body.rules_fired,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"status": "logged"}


@v1.get("/esg/portfolio-audit")
async def esg_portfolio_audit(
    ai_ids: str,
    market: str = "EU",
):
    """Comma-separated ai_ids."""
    try:
        ids = [int(x.strip()) for x in ai_ids.split(",") if x.strip()]
    except ValueError:
        raise HTTPException(400, "Invalid ai_ids")
    rules = await db.esg_rules.find({}, {"_id": 0}).to_list(50)
    out = {"green": 0, "amber": 0, "red": 0, "items": []}
    for ai_id in ids:
        ai = await db.active_ingredients.find_one({"ai_id": ai_id}, {"_id": 0})
        if not ai:
            continue
        reg = await db.regulatory_status.find({"ai_id": ai_id}, {"_id": 0}).to_list(20)
        mrls = await db.mrl.find({"ai_id": ai_id}, {"_id": 0}).to_list(50)
        res = evaluate_esg(ai, rules, reg, mrls, market)
        d = res["decision"]
        out[d.lower()] += 1
        out["items"].append({
            "ai_id": ai_id,
            "ai_name": ai["ai_name"],
            "decision": d,
            "score": res["score"],
            "rules_fired": [r["rule_name"] for r in res["rules_fired"]],
        })
    total = max(1, len(out["items"]))
    out["pct_green"] = round(out["green"] / total * 100, 1)
    out["pct_amber"] = round(out["amber"] / total * 100, 1)
    out["pct_red"] = round(out["red"] / total * 100, 1)
    return out


# ============= RECOMMENDATIONS =============
@v1.get("/recommend/molecules")
async def recommend_molecules(
    pest_id: int,
    crop_id: Optional[int] = None,
    district_id: Optional[int] = None,
):
    q: dict = {"pest_id": pest_id}
    if crop_id:
        q["crop_id"] = crop_id
    recs = await db.molecule_recommendations.find(q, {"_id": 0}).sort("rank", 1).to_list(20)
    if not recs and crop_id:
        # fallback: any crop for the pest
        recs = await db.molecule_recommendations.find({"pest_id": pest_id}, {"_id": 0}).sort("rank", 1).to_list(20)
    ai_ids = [r["ai_id"] for r in recs]
    ais = await db.active_ingredients.find({"ai_id": {"$in": ai_ids}}, {"_id": 0}).to_list(20)
    name_map = {a["ai_id"]: a for a in ais}
    for r in recs:
        ai = name_map.get(r["ai_id"], {})
        r["ai_name"] = ai.get("ai_name")
        r["category"] = ai.get("category")
        r["moa_class"] = ai.get("moa_class")
    return recs


# ============= STOCK PLACEMENT =============
@v1.get("/stock/recommendations")
async def stock_recommendations(ai_id: int, horizon_weeks: int = 12):
    rows = await db.stock_recommendations.find(
        {"ai_id": ai_id}, {"_id": 0}
    ).sort("priority_score", -1).to_list(50)
    districts = await db.districts.find({}, {"_id": 0}).to_list(50)
    d_map = {d["district_id"]: d["district_name"] for d in districts}

    # Build a richer per-district reasoning from real pest_risk + forecasts.
    ai = await db.active_ingredients.find_one({"ai_id": ai_id}, {"_id": 0}) or {}
    eu_status = await db.regulatory_status.find_one({"ai_id": ai_id, "jurisdiction": "EU"}, {"_id": 0}) or {}
    is_eu_safe = eu_status.get("status") == "registered" and not ai.get("pan_hhp_flag")
    is_eu_red = eu_status.get("status") == "banned"

    # Top pest per district + a flagship forecast value
    pests = await db.pests.find({}, {"_id": 0}).to_list(50)
    pest_map = {p["pest_id"]: p["pest_name"] for p in pests}

    for r in rows:
        d_id = r["district_id"]
        r["district_name"] = d_map.get(d_id)
        # Top pest in this district
        top_pest = await db.pest_risk.find(
            {"district_id": d_id}, {"_id": 0}
        ).sort("risk_score", -1).limit(1).to_list(1)
        pest_phrase = ""
        if top_pest:
            tp = top_pest[0]
            pest_phrase = f"{pest_map.get(tp['pest_id'], 'Pest')} pressure {tp['risk_level']} ({tp['risk_score']}/10)"
        # Forecast demand for this molecule in this district
        fc = await db.forecasts.find(
            {"ai_id": ai_id, "district_id": d_id}, {"_id": 0}
        ).sort("target_month", 1).to_list(20)
        demand_idx = "—"
        if fc:
            high = sum(1 for f in fc[:3] if f.get("demand_index") == "HIGH")
            demand_idx = "HIGH" if high >= 2 else ("MEDIUM" if any(f.get("demand_index") == "MEDIUM" for f in fc[:3]) else "LOW")

        score = r["priority_score"]
        # Compose reasoning
        parts = []
        if score >= 75:
            parts.append(f"ACT NOW — {r['district_name']} is in the top tier this horizon")
        elif score >= 50:
            parts.append(f"Monitor closely — {r['district_name']} showing buildup")
        else:
            parts.append(f"Hold inventory — {r['district_name']} below threshold")
        if pest_phrase:
            parts.append(pest_phrase)
        parts.append(f"forecast demand index {demand_idx}")
        if is_eu_red:
            parts.append("ESG headwind in EU — pivot to domestic placement")
        elif eu_status.get("status") == "restricted":
            parts.append(f"EU {eu_status.get('status')} — favour domestic placement")
        elif is_eu_safe and ai.get("category") == "Insecticide":
            parts.append("ESG-safe; defensible against neonic rotation pressure")
        elif ai.get("pan_hhp_flag"):
            parts.append("PAN HHP flag — premium markets disfavor")
        r["reasoning"] = ". ".join(parts) + "."

    return rows


@v1.get("/stock/priority-map")
async def stock_priority_map(ai_id: int):
    rows = await db.stock_recommendations.find({"ai_id": ai_id}, {"_id": 0}).to_list(50)
    districts = await db.districts.find({}, {"_id": 0}).to_list(50)
    d_map = {d["district_id"]: d for d in districts}
    out = []
    for r in rows:
        d = d_map.get(r["district_id"])
        if not d:
            continue
        out.append({
            "district_id": r["district_id"],
            "district_name": d["district_name"],
            "lat": d["centroid_lat"],
            "lng": d["centroid_lng"],
            "priority_score": r["priority_score"],
            "action": r["action"],
        })
    return out


# ============= ASK AGROINTEL (LLM) =============
class AskBody(BaseModel):
    question: str


@v1.post("/ask")
async def ask(body: AskBody, user: dict = Depends(get_current_user)):
    intent_data = await classify_intent(body.question)
    intent = intent_data["intent"]
    params = intent_data["params"]
    explanation = intent_data["explanation"]
    result = await execute_intent(db, intent, params)
    return {
        "question": body.question,
        "intent": intent,
        "params": params,
        "query_explanation": explanation,
        "answer": result.get("answer"),
        "data": result.get("data"),
        "chart_type": result.get("chart_type"),
        "x_key": result.get("x_key"),
        "y_key": result.get("y_key"),
    }


# ============= ADMIN / SETTINGS =============
@v1.get("/admin/counts")
async def admin_counts(_: dict = Depends(require_admin)):
    return await get_counts(db)


@v1.post("/admin/reseed")
async def admin_reseed(_: dict = Depends(require_admin)):
    await seed_all(db, force=True)
    return {"status": "reseeded", "counts": await get_counts(db)}


# ============= REAL MODEL DATA (DPPQS-based forecast) =============
@v1.get("/model/forecast")
async def model_forecast():
    """Validated Punjab state forecast + accuracy proof."""
    pf = await db.model_punjab_forecast.find_one({}, {"_id": 0})
    val = await db.model_validation.find_one({}, {"_id": 0})
    if not pf:
        raise HTTPException(404, "Model forecast not loaded")
    return {"forecast": pf, "validation": val}


@v1.get("/model/validation")
async def model_validation():
    val = await db.model_validation.find_one({}, {"_id": 0})
    if not val:
        raise HTTPException(404, "Validation not loaded")
    return val


@v1.get("/model/districts")
async def model_districts(pesticide_type: Optional[str] = None):
    """All 21 Punjab district estimates, ranked by total (or by a pesticide type)."""
    rows = await db.model_district_estimates.find({}, {"_id": 0}).to_list(50)
    if pesticide_type and pesticide_type in ("insecticide", "fungicide", "herbicide"):
        rows.sort(key=lambda r: (r.get("by_type_mt") or {}).get(pesticide_type, 0), reverse=True)
    else:
        rows.sort(key=lambda r: r.get("estimated_mt", 0), reverse=True)
    return rows


@v1.get("/model/districts/{name}")
async def model_district_one(name: str):
    key = normalize_district(name)
    if not key:
        raise HTTPException(404, "Unknown district")
    r = await db.model_district_estimates.find_one({"district": key}, {"_id": 0})
    if not r:
        raise HTTPException(404, "District estimate not found")
    return r


@v1.get("/model/molecules/{name}")
async def model_molecules(name: str):
    key = normalize_district(name)
    if not key:
        raise HTTPException(404, "Unknown district")
    doc = await db.model_molecule_estimates.find_one({"district": key}, {"_id": 0})
    if not doc:
        raise HTTPException(404, f"No molecule-level estimates for {title_district(key)} (covered: Fazilka, Bathinda, Sangrur)")
    return doc


@v1.get("/model/seasonal/{name}")
async def model_seasonal(name: str):
    key = normalize_district(name)
    if not key:
        raise HTTPException(404, "Unknown district")
    doc = await db.model_seasonal_profile.find_one({"district": key}, {"_id": 0})
    if not doc:
        raise HTTPException(404, f"No seasonal profile for {title_district(key)} (covered: Fazilka, Bathinda, Sangrur)")
    return doc


@v1.get("/model/counts")
async def model_counts(_: dict = Depends(require_admin)):
    return await get_model_counts(db)


@v1.get("/model/combination")
async def model_combination():
    """Flagship agronomic combination analysis (Chlorantraniliprole + Thiamethoxam)."""
    agro = await db.model_agronomic.find_one({}, {"_id": 0})
    if not agro or not agro.get("combination_example"):
        raise HTTPException(404, "No combination analysis loaded")
    return agro["combination_example"]


@v1.get("/model/molecule-ranking")
async def model_molecule_ranking(category: str = "general"):
    """Agronomic molecule rankings: general | sucking | chewing."""
    agro = await db.model_agronomic.find_one({}, {"_id": 0})
    key = {"sucking": "sucking_pest_molecules", "chewing": "chewing_pest_molecules"}.get(
        category, "general_molecules")
    return (agro or {}).get(key, [])


@v1.get("/model/calibration")
async def model_calibration():
    return await db.model_calibrated.find_one({}, {"_id": 0})


@v1.get("/model/other-forecasts")
async def model_other_forecasts():
    return await db.model_other_forecasts.find({}, {"_id": 0}).to_list(50)


# ============= LIVE WEATHER + PEST RISK (Open-Meteo) =============
@v1.get("/live/pest-risk")
async def live_pest_risk_all():
    """Live computed pest risk for all 21 Punjab districts."""
    return await get_all_pest_risk()


@v1.get("/live/pest-risk/map")
async def live_pest_risk_map():
    """Map-ready: the 12 polygon districts coloured by their live max pest-risk score."""
    import asyncio
    items = list(GEOJSON_DISTRICT_TO_MODEL.items())
    results = await asyncio.gather(*[get_district_pest_risk(k) for _, k in items])
    out = []
    for (d_id, model_key), res in zip(items, results):
        lat, lng = DISTRICT_COORDS.get(model_key, (None, None))
        out.append({
            "district_id": d_id,
            "district_name": title_district(model_key),
            "lat": lat,
            "lng": lng,
            "risk_score": res.get("max_risk", 0),
            "risk_level": res.get("max_level", "LOW"),
            "top_pest": res["signals"][0]["pest"] if res.get("signals") else None,
        })
    return out


@v1.get("/live/pest-risk/{name}")
async def live_pest_risk_one(name: str):
    key = normalize_district(name)
    if not key:
        raise HTTPException(404, "Unknown district")
    return await get_district_pest_risk(key)


@v1.get("/live/weather/{name}")
async def live_weather_one(name: str):
    key = normalize_district(name)
    if not key:
        raise HTTPException(404, "Unknown district")
    w = await get_district_weather(key)
    return {"district": key, "district_title": title_district(key), "weather": w}


# Mount
api.include_router(v1)
app.include_router(api)


@app.get("/")
async def root():
    return {"service": "agrointel", "status": "ok", "docs": "/docs"}
