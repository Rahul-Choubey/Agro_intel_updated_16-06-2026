"""AgroIntel — tests for the REINGESTED agrointel_complete.json model + live
weather pest-risk + Ask AgroIntel intents.

Updated for new shapes:
 - district_estimates: dominant_group (was top_crop_driver)
 - validation: major_states / small_states (was median_error_pct flat)
 - 6 covered districts: Fazilka, Bathinda, Mansa, Sangrur, Muktsar, Ludhiana
 - NEW endpoints: /model/combination, /model/molecule-ranking, /model/calibration, /model/other-forecasts
 - NEW Ask intents: combination_targeting, molecule_recommendation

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
# MODEL FORECAST endpoints — NEW SHAPES
# ============================================================================
class TestModelForecast:
    def test_punjab_forecast_with_validation_shape(self, s):
        r = s.get(f"{API}/model/forecast", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert "forecast" in d and "validation" in d
        # Punjab forecast 5152.6 MT
        f = d["forecast"]
        assert abs(f["forecast_mt"] - 5152.6) < 1.0
        assert f["lower"] < f["upper"]
        assert "major" in f["confidence_tier"].lower()
        # validation new shape
        v = d["validation"]
        assert "major_states" in v and "small_states" in v
        assert abs(v["major_states"]["median_error_pct"] - 8.4) < 0.5
        assert abs(v["small_states"]["median_error_pct"] - 18.8) < 1.0

    def test_districts_21_corrected_top3(self, s):
        r = s.get(f"{API}/model/districts", timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 21
        # New corrected numbers + dominant_group field
        top3 = rows[:3]
        assert top3[0]["district_title"].lower() == "fazilka"
        assert abs(top3[0]["estimated_mt"] - 614.9) < 1.0
        assert top3[0]["dominant_group"] == "Fibre"
        assert top3[1]["district_title"].lower() == "bathinda"
        assert abs(top3[1]["estimated_mt"] - 563.1) < 1.0
        assert top3[1]["dominant_group"] == "Fibre"
        assert top3[2]["district_title"].lower() == "mansa"
        assert abs(top3[2]["estimated_mt"] - 380.4) < 1.0
        assert top3[2]["dominant_group"] == "Fibre"
        # field rename: old "top_crop_driver" must be gone
        assert "top_crop_driver" not in top3[0], "old key top_crop_driver must be removed"

    def test_districts_insecticide_ranking(self, s):
        r = s.get(f"{API}/model/districts", params={"pesticide_type": "insecticide"}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        top4 = [x["district_title"].lower() for x in rows[:4]]
        for d in ("fazilka", "bathinda", "mansa"):
            assert d in top4, f"{d} not in top4: {top4}"

    @pytest.mark.parametrize("district", ["Fazilka", "Bathinda", "Mansa", "Sangrur", "Muktsar", "Ludhiana"])
    def test_molecules_covered_6_districts(self, s, district):
        r = s.get(f"{API}/model/molecules/{district}", timeout=20)
        assert r.status_code == 200, f"{district} should be covered (got {r.status_code})"

    def test_molecules_patiala_404_honest(self, s):
        r = s.get(f"{API}/model/molecules/Patiala", timeout=20)
        assert r.status_code == 404
        detail = (r.json().get("detail") or "").lower()
        # Should mention the 6 covered districts
        assert "fazilka" in detail and "bathinda" in detail

    @pytest.mark.parametrize("district", ["Fazilka", "Bathinda", "Mansa", "Sangrur", "Muktsar", "Ludhiana"])
    def test_seasonal_covered_6_districts(self, s, district):
        r = s.get(f"{API}/model/seasonal/{district}", timeout=20)
        assert r.status_code == 200, f"{district} should be covered"


# ============================================================================
# NEW endpoints: combination / molecule-ranking / calibration / other-forecasts
# ============================================================================
class TestNewModelEndpoints:
    def test_combination(self, s):
        r = s.get(f"{API}/model/combination", timeout=20)
        assert r.status_code == 200
        d = r.json()
        ca = d["combination_analysis"]
        assert ca["molecule_a"]["name"] == "Chlorantraniliprole"
        assert ca["molecule_a"]["irac"] == "28"
        assert ca["molecule_b"]["name"] == "Thiamethoxam"
        assert ca["molecule_b"]["irac"] == "4A"
        # Honesty: recommended districts / seasonal window / currently_active_pests fields exist
        for k in ("recommended_districts", "seasonal_window", "currently_active_pests"):
            assert k in d, f"missing {k} in combination response"

    def test_molecule_ranking_sucking(self, s):
        r = s.get(f"{API}/model/molecule-ranking", params={"category": "sucking"}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        names = [x["molecule"] for x in rows]
        assert "Thiamethoxam" in names
        assert "Imidacloprid" in names
        assert "Pymetrozine" in names

    def test_molecule_ranking_chewing(self, s):
        r = s.get(f"{API}/model/molecule-ranking", params={"category": "chewing"}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        names = [x["molecule"] for x in rows]
        # Chewing has only Emamectin benzoate per data spec
        assert "Emamectin benzoate" in names

    def test_molecule_ranking_general(self, s):
        r = s.get(f"{API}/model/molecule-ranking", params={"category": "general"}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert isinstance(rows, list) and len(rows) >= 1

    def test_calibration(self, s):
        r = s.get(f"{API}/model/calibration", timeout=20)
        assert r.status_code == 200
        d = r.json()
        intensities = d.get("intensities_mt_per_kha") or d.get("intensities") or {}
        for grp in ("Oilseed", "Cereal", "Pulse", "Cash Crop", "Fibre"):
            assert grp in intensities

    def test_other_forecasts(self, s):
        r = s.get(f"{API}/model/other-forecasts", timeout=20)
        assert r.status_code == 200
        rows = r.json()
        states = [x.get("state") for x in rows]
        assert any("Haryana" in (st or "") for st in states)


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
            assert k in w and w[k] is not None

    def test_pest_risk_sangrur(self, s):
        r = s.get(f"{API}/live/pest-risk/Sangrur", timeout=40)
        assert r.status_code == 200
        d = r.json()
        assert "signals" in d and len(d["signals"]) > 0
        for sig in d["signals"]:
            assert 0 <= sig["risk_score"] <= 10
            assert sig["risk_level"] in ("LOW", "MODERATE", "HIGH", "SEVERE")
            assert "recommended_molecules" in sig

    def test_pest_risk_map(self, s):
        r = s.get(f"{API}/live/pest-risk/map", timeout=60)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) >= 12
        for row in rows:
            assert "district_id" in row and "risk_score" in row
            assert "risk_level" in row and "top_pest" in row


# ============================================================================
# ASK AGROINTEL — intents (NEW + EXISTING)
# ============================================================================
class TestAskIntents:
    # NEW Intent A — Flagship combination
    def test_intent_combination_chlor_thia(self, s, auth):
        d = _ask(s, auth, "Where should I push Chlorantraniliprole + Thiamethoxam?")
        assert d["intent"] == "combination_targeting"
        ans = d.get("answer") or ""
        low = ans.lower()
        # Both modes of action mentioned
        assert "diamide" in low and "irac 28" in low
        assert "neonicotinoid" in low and "irac 4a" in low
        # Why combine (complementary + resistance)
        assert "complement" in low or "complementary" in low
        assert "resistance" in low
        # Ranked districts mentioned (at least one of the deep-dive districts)
        assert any(x in low for x in ("sangrur", "fazilka", "ludhiana", "bathinda"))
        # Agronomic label
        assert "agronomic" in low and "not historical sales" in low

    def test_intent_combination_unknown_combo_honest(self, s, auth):
        d = _ask(s, auth, "Where should I push Glyphosate + Mancozeb?")
        # Either falls into combination_targeting with honest message, or molecule_recommendation
        ans_low = (d.get("answer") or "").lower()
        # Must mention covered combination & not fabricate
        assert "chlorantraniliprole" in ans_low and "thiamethoxam" in ans_low
        # No fabricated MT numbers for Glyphosate+Mancozeb combo
        assert "glyphosate" not in ans_low or "currently covers" in ans_low or "ask me about" in ans_low

    # NEW Intent B — molecule recommendation by pest type
    def test_intent_molecule_rec_sucking(self, s, auth):
        d = _ask(s, auth, "Which molecules should I push for sucking pests?")
        assert d["intent"] == "molecule_recommendation"
        low = (d.get("answer") or "").lower()
        assert "thiamethoxam" in low and "imidacloprid" in low and "pymetrozine" in low
        assert "agronomic" in low

    def test_intent_molecule_rec_chewing(self, s, auth):
        d = _ask(s, auth, "Top molecules for caterpillars?")
        assert d["intent"] == "molecule_recommendation"
        low = (d.get("answer") or "").lower()
        assert "emamectin" in low
        assert "agronomic" in low

    def test_intent_molecule_rec_general(self, s, auth):
        d = _ask(s, auth, "Which molecules should I push?")
        assert d["intent"] == "molecule_recommendation"
        low = (d.get("answer") or "").lower()
        assert "agronomic" in low

    # Existing intent set
    def test_intent_district_targeting(self, s, auth):
        d = _ask(s, auth, "Which districts should I target for insecticides?")
        assert d["intent"] == "district_targeting"
        low = (d.get("answer") or "").lower()
        assert "fazilka" in low and "bathinda" in low and "mansa" in low
        assert "cotton" in low
        assert "estimated" in low

    def test_intent_district_forecast_bathinda(self, s, auth):
        d = _ask(s, auth, "What's the forecast for Bathinda?")
        assert d["intent"] == "district_forecast"
        ans = d.get("answer") or ""
        assert "563.1" in ans or "563" in ans
        low = ans.lower()
        assert "fibre" in low  # dominant group
        assert "estimated" in low

    def test_intent_punjab_forecast(self, s, auth):
        d = _ask(s, auth, "What's Punjab's pesticide forecast?")
        assert d["intent"] == "punjab_forecast"
        ans = d.get("answer") or ""
        assert "5,152.6" in ans or "5152.6" in ans
        low = ans.lower()
        assert "8.4" in ans or "8" in ans
        assert "valid" in low
        assert "small" in low or "low-confidence" in low

    def test_intent_top_molecules_muktsar_covered(self, s, auth):
        d = _ask(s, auth, "Top molecules in Muktsar?")
        assert d["intent"] == "top_molecules"
        low = (d.get("answer") or "").lower()
        assert "muktsar" in low
        # MUST not be honesty fallback
        assert "i only have" not in low and "only covered" not in low

    def test_intent_top_molecules_patiala_honest(self, s, auth):
        d = _ask(s, auth, "Top molecules in Patiala?")
        low = (d.get("answer") or "").lower()
        # Must mention 6 covered districts
        for cov in ("fazilka", "bathinda", "mansa", "sangrur", "muktsar", "ludhiana"):
            assert cov in low, f"missing {cov} in honest fallback"

    def test_intent_seasonal_sangrur(self, s, auth):
        d = _ask(s, auth, "When is demand highest in Sangrur?")
        assert d["intent"] == "seasonal_timing"
        low = (d.get("answer") or "").lower()
        assert "sangrur" in low
        assert "crop" in low and ("calendar" in low or "pattern" in low)

    def test_intent_pest_risk_bathinda(self, s, auth):
        d = _ask(s, auth, "What's the pest risk in Bathinda right now?")
        assert d["intent"] == "pest_risk"
        low = (d.get("answer") or "").lower()
        assert "bathinda" in low
        assert "live" in low or "weather" in low or "open-meteo" in low

    def test_intent_esg_chlorpyriphos(self, s, auth):
        d = _ask(s, auth, "Is Chlorpyriphos safe for EU export?")
        assert d["intent"] == "esg_check"
        ans = (d.get("answer") or "").upper()
        assert "RED" in ans

    def test_honest_out_of_scope_delhi(self, s, auth):
        d = _ask(s, auth, "Give me exact monthly sales for Delhi")
        low = (d.get("answer") or "").lower()
        # Must NOT fabricate
        assert "don't have" in low or "do not have" in low or d["intent"] in ("unknown", "out_of_scope")
        # No fabricated MT numbers for Delhi
        assert "delhi" not in low or "don't" in low or "punjab" in low or "i don't" in low
