"""Ask AgroIntel — natural language Q&A routed to safe Mongo lookups.

Uses Claude Sonnet 4.5 via emergentintegrations for intent + parameter extraction.
LLM never writes; backend executes pre-defined read-only queries.
"""
import json
import os
import uuid
import re
from emergentintegrations.llm.chat import LlmChat, UserMessage


INTENT_SYSTEM_PROMPT = """You are AgroIntel's natural-language query router for an Indian agrochemical (pesticide) market-intelligence platform.

Your ONLY job: read the user's question and return a single JSON object that classifies the question into ONE of these intents and extracts parameters. Never invent answers. Never include prose. Return ONLY the JSON object — no markdown fences.

Available intents:
1. "top_molecules_in_district"   — when the user asks for top molecules / products / consumption in a district. Params: { "district_name": str, "limit": int (default 5), "metric": "value"|"volume" }
2. "esg_check"                    — when the user asks if a molecule is safe / compliant / banned in a market. Params: { "molecule_name": str, "market": "EU"|"US"|"JP"|"IN" }
3. "pest_risk_ranking"            — when the user asks which districts have highest pest risk. Params: { "pest_name": str|null, "limit": int (default 5) }
4. "forecast_lookup"              — when the user asks for a forecast of a molecule (optionally in a district). Params: { "molecule_name": str, "district_name": str|null }
5. "molecule_recommendation"      — when the user asks what to spray / which molecule for a pest. Params: { "pest_name": str, "crop_name": str|null }
6. "unknown"                      — anything else.

Known Punjab districts: Amritsar, Bathinda, Ferozepur, Gurdaspur, Hoshiarpur, Jalandhar, Kapurthala, Ludhiana, Mansa, Moga, Patiala, Sangrur.
Known molecules include: Imidacloprid, Thiamethoxam, Acetamiprid, Chlorpyrifos, Tricyclazole, Pymetrozine, Chlorantraniliprole, Diafenthiuron, Glyphosate, Mancozeb, Azoxystrobin, Spinosad, etc.
Known pests: Brown Plant Hopper (BPH), Whitefly, Pink Bollworm, Yellow Stem Borer (YSB), Aphids, Thrips, Fruit Borer, Leaf Folder, Jassids, Armyworm.
Markets: EU, US, JP, IN.

Output schema:
{ "intent": "<one of above>", "params": { ... }, "explanation": "<one short sentence about how you interpreted the question>" }
"""


async def classify_intent(question: str) -> dict:
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        return {"intent": "unknown", "params": {}, "explanation": "LLM not configured."}
    chat = LlmChat(
        api_key=api_key,
        session_id=f"ask-{uuid.uuid4()}",
        system_message=INTENT_SYSTEM_PROMPT,
    ).with_model("anthropic", "claude-sonnet-4-5-20250929")
    msg = UserMessage(text=question)
    try:
        raw = await chat.send_message(msg)
    except Exception as e:
        return {"intent": "unknown", "params": {}, "explanation": f"LLM error: {e}"}
    if not isinstance(raw, str):
        raw = str(raw)
    # Extract JSON object from response
    text = raw.strip()
    # Strip code fences
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return {"intent": "unknown", "params": {}, "explanation": f"Could not parse LLM output: {raw[:200]}"}
    try:
        data = json.loads(m.group(0))
    except Exception:
        return {"intent": "unknown", "params": {}, "explanation": f"Invalid JSON from LLM: {raw[:200]}"}
    return {
        "intent": data.get("intent", "unknown"),
        "params": data.get("params", {}) or {},
        "explanation": data.get("explanation", ""),
    }


# ---------- Intent executors (read-only Mongo) ----------
async def _find_district_id(db, name: str):
    if not name:
        return None
    d = await db.districts.find_one(
        {"district_name": {"$regex": f"^{re.escape(name)}$", "$options": "i"}}, {"_id": 0}
    )
    return d


async def _find_molecule(db, name: str):
    if not name:
        return None
    return await db.active_ingredients.find_one(
        {"ai_name": {"$regex": f"^{re.escape(name)}$", "$options": "i"}}, {"_id": 0}
    )


async def _find_pest(db, name: str):
    if not name:
        return None
    return await db.pests.find_one(
        {"$or": [
            {"pest_name": {"$regex": re.escape(name), "$options": "i"}},
            {"pest_code": {"$regex": f"^{re.escape(name)}$", "$options": "i"}},
        ]}, {"_id": 0}
    )


async def _find_crop(db, name: str):
    if not name:
        return None
    return await db.crops.find_one(
        {"crop_name": {"$regex": f"^{re.escape(name)}$", "$options": "i"}}, {"_id": 0}
    )


async def execute_intent(db, intent: str, params: dict) -> dict:
    """Run a safe Mongo lookup for the classified intent."""
    if intent == "top_molecules_in_district":
        district = await _find_district_id(db, params.get("district_name", ""))
        if not district:
            return {"answer": f"District '{params.get('district_name')}' not found.", "data": [], "chart_type": None}
        limit = int(params.get("limit") or 5)
        metric = params.get("metric") or "value"
        field = "value_inr_lakh" if metric == "value" else "volume_kl"
        pipeline = [
            {"$match": {"district_id": district["district_id"]}},
            {"$group": {"_id": "$ai_id", "total": {"$sum": f"${field}"}}},
            {"$sort": {"total": -1}},
            {"$limit": limit},
        ]
        agg = await db.consumption.aggregate(pipeline).to_list(limit)
        ais = await db.active_ingredients.find(
            {"ai_id": {"$in": [a["_id"] for a in agg]}}, {"_id": 0}
        ).to_list(limit)
        name_map = {a["ai_id"]: a["ai_name"] for a in ais}
        rows = [{"molecule": name_map.get(a["_id"], f"AI {a['_id']}"), "total": round(a["total"], 2)} for a in agg]
        answer = f"Top {len(rows)} molecules in {district['district_name']} by {metric}:\n" + "\n".join(
            [f"  {i+1}. {r['molecule']} — {r['total']:,}" + (" lakh INR" if metric == "value" else " KL") for i, r in enumerate(rows)]
        )
        return {"answer": answer, "data": rows, "chart_type": "bar", "x_key": "molecule", "y_key": "total"}

    if intent == "esg_check":
        ai = await _find_molecule(db, params.get("molecule_name", ""))
        if not ai:
            return {"answer": f"Molecule '{params.get('molecule_name')}' not found.", "data": [], "chart_type": None}
        from .esg import evaluate_esg
        rules = await db.esg_rules.find({}, {"_id": 0}).to_list(50)
        reg = await db.regulatory_status.find({"ai_id": ai["ai_id"]}, {"_id": 0}).to_list(20)
        mrls = await db.mrl.find({"ai_id": ai["ai_id"]}, {"_id": 0}).to_list(50)
        result = evaluate_esg(ai, rules, reg, mrls, params.get("market") or "EU")
        decision = result["decision"]
        emoji = "🟢" if decision == "GREEN" else ("🟡" if decision == "AMBER" else "🔴")
        answer = f"{emoji} {ai['ai_name']} for {result['market']} export: {decision} (score {result['score']}/100). " + \
                 ("No issues fired." if not result["rules_fired"] else f"{len(result['rules_fired'])} rule(s) fired: " + ", ".join(r["rule_name"] for r in result["rules_fired"]))
        return {"answer": answer, "data": result, "chart_type": "esg_card"}

    if intent == "pest_risk_ranking":
        pest = await _find_pest(db, params.get("pest_name") or "")
        match = {}
        if pest:
            match["pest_id"] = pest["pest_id"]
        pipeline = [
            {"$match": match},
            {"$group": {"_id": "$district_id", "max_risk": {"$max": "$risk_score"}}},
            {"$sort": {"max_risk": -1}},
            {"$limit": int(params.get("limit") or 5)},
        ]
        agg = await db.pest_risk.aggregate(pipeline).to_list(20)
        districts = await db.districts.find({"district_id": {"$in": [a["_id"] for a in agg]}}, {"_id": 0}).to_list(20)
        name_map = {d["district_id"]: d["district_name"] for d in districts}
        rows = [{"district": name_map.get(a["_id"]), "risk_score": round(a["max_risk"], 2)} for a in agg]
        pest_label = pest["pest_name"] if pest else "all pests"
        answer = f"Top districts by {pest_label} risk:\n" + "\n".join([f"  {i+1}. {r['district']} — risk {r['risk_score']}/10" for i, r in enumerate(rows)])
        return {"answer": answer, "data": rows, "chart_type": "bar", "x_key": "district", "y_key": "risk_score"}

    if intent == "forecast_lookup":
        ai = await _find_molecule(db, params.get("molecule_name", ""))
        if not ai:
            return {"answer": f"Molecule '{params.get('molecule_name')}' not found.", "data": [], "chart_type": None}
        match = {"ai_id": ai["ai_id"]}
        if params.get("district_name"):
            d = await _find_district_id(db, params["district_name"])
            if d:
                match["district_id"] = d["district_id"]
        rows = await db.forecasts.find(match, {"_id": 0}).sort("target_month", 1).to_list(200)
        # Aggregate by month if multiple districts
        if "district_id" not in match:
            from collections import defaultdict
            agg = defaultdict(float)
            for r in rows:
                agg[r["target_month"]] += r["predicted_volume"]
            data = [{"target_month": k, "predicted_volume": round(v, 3)} for k, v in sorted(agg.items())]
        else:
            data = [{"target_month": r["target_month"], "predicted_volume": r["predicted_volume"],
                     "lower_ci": r["lower_ci"], "upper_ci": r["upper_ci"]} for r in rows]
        loc = f" in {params.get('district_name')}" if params.get("district_name") else " (Punjab total)"
        answer = f"12-month forecast for {ai['ai_name']}{loc}: showing {len(data)} months."
        return {"answer": answer, "data": data, "chart_type": "line", "x_key": "target_month", "y_key": "predicted_volume"}

    if intent == "molecule_recommendation":
        pest = await _find_pest(db, params.get("pest_name") or "")
        if not pest:
            return {"answer": f"Pest '{params.get('pest_name')}' not found.", "data": [], "chart_type": None}
        crop = await _find_crop(db, params.get("crop_name") or "")
        match = {"pest_id": pest["pest_id"]}
        if crop:
            match["crop_id"] = crop["crop_id"]
        recs = await db.molecule_recommendations.find(match, {"_id": 0}).sort("rank", 1).to_list(10)
        ais = await db.active_ingredients.find({"ai_id": {"$in": [r["ai_id"] for r in recs]}}, {"_id": 0}).to_list(20)
        name_map = {a["ai_id"]: a["ai_name"] for a in ais}
        rows = [{"rank": r["rank"], "molecule": name_map.get(r["ai_id"]), "efficacy_pct": r["efficacy_pct"], "esg_score": r["esg_score"], "rationale": r["rationale"]} for r in recs]
        answer = f"Recommended molecules for {pest['pest_name']}" + (f" on {crop['crop_name']}" if crop else "") + ":\n" + "\n".join([f"  #{r['rank']} {r['molecule']} — eff {r['efficacy_pct']}%, ESG {r['esg_score']}" for r in rows])
        return {"answer": answer, "data": rows, "chart_type": "table"}

    return {"answer": "Sorry, I couldn't understand the question. Try one of the example prompts.", "data": [], "chart_type": None}
