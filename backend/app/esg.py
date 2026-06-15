"""ESG rules engine for AgroIntel.

Decision logic:
- Evaluate 8 rules against a molecule + target market.
- If ANY RED fires -> RED. Else if any AMBER -> AMBER. Else GREEN.
- Score: start at 100, -40 per RED, -15 per AMBER. Floor 0.
"""
from typing import Dict, List, Any


def evaluate_esg(
    ai: Dict[str, Any],
    rules: List[Dict[str, Any]],
    reg_statuses: List[Dict[str, Any]],
    mrls: List[Dict[str, Any]],
    market: str,
) -> Dict[str, Any]:
    """Return decision dict with: decision, score, rules_fired, regulatory_status, mrl_comparison."""
    market = (market or "EU").upper()
    rules_by_code = {r["rule_code"]: r for r in rules}
    fired: List[Dict[str, Any]] = []

    def fire(code: str, extra: Dict[str, Any] = None):
        r = rules_by_code.get(code)
        if not r:
            return
        item = {
            "rule_code": r["rule_code"],
            "rule_name": r["rule_name"],
            "description": r["description"],
            "severity": r["severity"],
        }
        if extra:
            item.update(extra)
        fired.append(item)

    # 1. WHO Ia/Ib
    if (ai.get("who_hazard_class") or "").strip() in ("Ia", "Ib"):
        fire("WHO_IA_IB", {"detail": f"WHO class = {ai.get('who_hazard_class')}"})
    # 2. PAN HHP
    if ai.get("pan_hhp_flag"):
        fire("PAN_HHP")
    # 3. Stockholm POP
    if ai.get("stockholm_pop_flag"):
        fire("STOCKHOLM_POP")
    # 4 & 5. EU status
    eu_status = next((r for r in reg_statuses if r["jurisdiction"] == "EU"), None)
    if market == "EU" and eu_status:
        if eu_status["status"] == "banned":
            fire("EU_BANNED", {"detail": eu_status.get("notes")})
        elif eu_status["status"] == "restricted":
            fire("EU_RESTRICTED", {"detail": eu_status.get("notes")})
    # 6. MRL exceeded — heuristic: any MRL row in target market < 0.05 mg/kg
    mrl_market = [m for m in mrls if m["country_code"] == market]
    low_mrl = [m for m in mrl_market if m["mrl_mg_per_kg"] is not None and m["mrl_mg_per_kg"] < 0.05]
    if low_mrl:
        fire(
            "MRL_EXCEEDED",
            {"detail": f"{len(low_mrl)} crop(s) have ultra-low {market} MRL (<0.05 mg/kg)"},
        )
    # 7 & 8. India status
    if ai.get("india_status") == "banned":
        fire("INDIA_BANNED")
    elif ai.get("india_status") == "restricted":
        fire("INDIA_RESTRICTED")

    # Decision
    has_red = any(f["severity"] == "RED" for f in fired)
    has_amber = any(f["severity"] == "AMBER" for f in fired)
    decision = "RED" if has_red else ("AMBER" if has_amber else "GREEN")

    # Score
    score = 100
    for f in fired:
        if f["severity"] == "RED":
            score -= 40
        elif f["severity"] == "AMBER":
            score -= 15
    score = max(0, score)

    return {
        "decision": decision,
        "score": score,
        "rules_fired": fired,
        "regulatory_status": reg_statuses,
        "mrl_comparison": mrls,
        "market": market,
    }
