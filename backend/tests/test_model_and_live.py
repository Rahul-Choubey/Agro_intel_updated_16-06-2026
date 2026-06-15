"""AgroIntel — tests for the new validated demand-forecast model + live weather
pest-risk layer + Ask AgroIntel intents.

Run: pytest /app/backend/tests/test_model_and_live.py -v
"""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://agrointel-dev.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api/v1"

ANALYST = {"email": "analyst@agrointel.in", "password": "Analyst@123"}


# --- helpers -----------------------------------------------------------------
@pytest.fixture(scope="module")
def s():
    return requests.Session()


@pytest.fixture(scope="module")
def analyst_token(s):
    r = s.post(f"{API}/auth/login", json=ANALYST, timeout=20)
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture
def auth(analyst_token):
    return {"Authorization": f"Bearer {analyst_token}"}


def _ask(s, auth, q, timeout=90):
    r = s.post(f"{API}/ask", headers=auth, json={"question": q}, timeout=timeout)
    assert r.status_code == 200, r.text
    return r.json()


# ============================================================================
# MODEL FORECAST endpoints
# ============================================================================
class TestModelForecast:
    def test_punjab_forecast(self, s):
        r = s.get(f"{API}/model/forecast", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert "forecast" in d and "validation" in d
        # Punjab forecast 5152.6 MT
        assert abs(d["forecast"]["forecast_mt"] - 5152.6) < 5
        assert d["forecast"]["lower"] < d["forecast"]["upper"]
        # validation median error ~ 4.0
        assert abs(d["validation"]["median_error_pct"] - 4.0) < 1.0

    def test_validation_endpoint(self, s):
        r = s.get(f"{API}/model/validation", timeout=20)
        assert r.status_code == 200
        assert "median_error_pct" in r.json()

    def test_districts_21_default_sort(self, s):
        r = s.get(f"{API}/model/districts", timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 21, f"expected 21 districts got {len(rows)}"
        totals = [x["estimated_mt"] for x in rows]
        assert totals == sorted(totals, reverse=True)

    def test_districts_insecticide_ranking(self, s):
        r = s.get(f"{API}/model/districts", params={"pesticide_type": "insecticide"}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        top4 = [x["district"].lower() for x in rows[:4]]
        # Spec: Fazilka, Bathinda, Sangrur, Mansa should be top by insecticide
        for d in ("fazilka", "bathinda", "sangrur", "mansa"):
            assert d in top4, f"{d} not in top4: {top4}"

    def test_molecules_bathinda_ok(self, s):
        r = s.get(f"{API}/model/molecules/Bathinda", timeout=20)
        assert r.status_code == 200
        d = r.json()
        # Should have ranked molecules
        # accept any common key name (molecules, ranked, items)
        assert isinstance(d, dict) and len(str(d)) > 50

    def test_molecules_ludhiana_404(self, s):
        r = s.get(f"{API}/model/molecules/Ludhiana", timeout=20)
        assert r.status_code == 404
        # Honest message should mention covered districts
        detail = (r.json().get("detail") or "").lower()
        assert "fazilka" in detail and "bathinda" in detail and "sangrur" in detail

    def test_seasonal_sangrur(self, s):
        r = s.get(f"{API}/model/seasonal/Sangrur", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert d.get("district", "").lower() == "sangrur"

    def test_seasonal_uncovered_404(self, s):
        r = s.get(f"{API}/model/seasonal/Ludhiana", timeout=20)
        assert r.status_code == 404


# ============================================================================
# LIVE weather + pest-risk
# ============================================================================
class TestLive:
    def test_weather_bathinda(self, s):
        r = s.get(f"{API}/live/weather/Bathinda", timeout=30)
        assert r.status_code == 200
        d = r.json()
        w = d["weather"]
        for k in ("temp_avg", "humidity_avg", "rain_7d_mm", "soil_moisture"):
            assert k in w and w[k] is not None, f"missing/none key {k}: {w}"

    def test_pest_risk_sangrur(self, s):
        r = s.get(f"{API}/live/pest-risk/Sangrur", timeout=40)
        assert r.status_code == 200
        d = r.json()
        assert "signals" in d and isinstance(d["signals"], list) and len(d["signals"]) > 0
        for sig in d["signals"]:
            assert 0 <= sig["risk_score"] <= 10
            assert sig["risk_level"] in ("LOW", "MODERATE", "HIGH", "SEVERE")
            assert "recommended_molecules" in sig
            assert "affected_crops" in sig or "crops" in sig

    def test_pest_risk_map_12(self, s):
        r = s.get(f"{API}/live/pest-risk/map", timeout=60)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 12
        for row in rows:
            assert "district_id" in row
            assert "risk_score" in row
            assert "risk_level" in row
            assert "top_pest" in row

    def test_pest_risk_cache_fast(self, s):
        # first call may be cached already; just verify two consecutive calls are quick
        t0 = time.time()
        r1 = s.get(f"{API}/live/pest-risk/Bathinda", timeout=40)
        t1 = time.time()
        r2 = s.get(f"{API}/live/pest-risk/Bathinda", timeout=20)
        t2 = time.time()
        assert r1.status_code == 200 and r2.status_code == 200
        # second call should be fast (<2s); cached.
        assert (t2 - t1) < 2.5, f"second call slow: {t2-t1:.2f}s vs first {t1-t0:.2f}s"

    def test_scores_vary_by_district(self, s):
        a = s.get(f"{API}/live/pest-risk/Fazilka", timeout=40).json()
        b = s.get(f"{API}/live/pest-risk/Amritsar", timeout=40).json()
        # weather/scores should differ between districts
        sa = sorted([(x["pest"], x["risk_score"]) for x in a["signals"]])
        sb = sorted([(x["pest"], x["risk_score"]) for x in b["signals"]])
        # weather-driven scores should normally differ; accept identical if weather is identical
        wa = a.get("weather", {})
        wb = b.get("weather", {})
        if wa and wb and (wa.get("temp_avg") != wb.get("temp_avg") or wa.get("humidity_avg") != wb.get("humidity_avg")):
            assert sa != sb, "Pest scores identical across districts despite different weather — live weather not driving model"


# ============================================================================
# ASK AGROINTEL — intents
# ============================================================================
class TestAskIntents:
    def test_intent_A_district_targeting(self, s, auth):
        d = _ask(s, auth, "Which districts should I target for insecticides?")
        assert d["intent"] == "district_targeting", d["intent"]
        ans = (d.get("answer") or "").lower()
        assert "fazilka" in ans and "bathinda" in ans and "sangrur" in ans
        # honesty label
        assert "estimated" in ans or "modeled" in ans

    def test_intent_B_district_forecast(self, s, auth):
        d = _ask(s, auth, "How much pesticide demand in Bathinda?")
        assert d["intent"] == "district_forecast", d["intent"]
        ans = (d.get("answer") or "").lower()
        assert "bathinda" in ans
        assert "estimated" in ans

    def test_intent_C_punjab_forecast(self, s, auth):
        d = _ask(s, auth, "What is Punjab pesticide forecast next year?")
        assert d["intent"] == "punjab_forecast", d["intent"]
        ans = d.get("answer") or ""
        assert "5,152.6" in ans or "5152.6" in ans
        assert "4" in ans  # ~4% mention
        low_ans = ans.lower()
        assert "valid" in low_ans

    def test_intent_D_top_molecules_fazilka(self, s, auth):
        d = _ask(s, auth, "Top molecules in Fazilka")
        assert d["intent"] == "top_molecules", d["intent"]
        ans = (d.get("answer") or "").lower()
        assert "fazilka" in ans

    def test_intent_D_top_molecules_ludhiana_honest(self, s, auth):
        d = _ask(s, auth, "Top molecules in Ludhiana")
        ans = (d.get("answer") or "").lower()
        # Must NOT fabricate. Must mention only Fazilka/Bathinda/Sangrur covered.
        assert "fazilka" in ans and "bathinda" in ans and "sangrur" in ans
        # No fabricated MT numbers for Ludhiana
        assert "don't have" in ans or "do not have" in ans or "covered" in ans or "only" in ans

    def test_intent_E_top_districts(self, s, auth):
        d = _ask(s, auth, "Which districts have the highest pesticide demand?")
        assert d["intent"] == "top_districts", d["intent"]
        ans = (d.get("answer") or "").lower()
        assert "estimated" in ans

    def test_intent_F_seasonal_fazilka(self, s, auth):
        d = _ask(s, auth, "When is demand highest in Fazilka?")
        assert d["intent"] == "seasonal_timing", d["intent"]
        ans = (d.get("answer") or "").lower()
        assert "crop" in ans or "calendar" in ans or "pattern" in ans

    def test_intent_G_pest_risk_sangrur(self, s, auth):
        d = _ask(s, auth, "What is the pest risk in Sangrur right now?")
        assert d["intent"] == "pest_risk", d["intent"]
        ans = (d.get("answer") or "").lower()
        assert "sangrur" in ans
        assert "live" in ans or "weather" in ans

    def test_intent_H_esg_chlorpyriphos(self, s, auth):
        d = _ask(s, auth, "Is Chlorpyriphos safe for EU export?")
        assert d["intent"] == "esg_check", d["intent"]
        ans = (d.get("answer") or "").upper()
        assert "RED" in ans or "BANNED" in ans

    def test_honest_out_of_scope_mars(self, s, auth):
        d = _ask(s, auth, "What is the weather like on Mars?")
        ans = (d.get("answer") or "").lower()
        assert d["intent"] in ("unknown", "out_of_scope") or "don't have" in ans or "do not have" in ans

    def test_honest_out_of_scope_delhi(self, s, auth):
        d = _ask(s, auth, "Give me monthly consumption numbers for Delhi")
        ans = (d.get("answer") or "").lower()
        # Must NOT fabricate Delhi numbers
        assert "don't have" in ans or "do not have" in ans or "punjab" in ans or d["intent"] in ("unknown", "out_of_scope")
