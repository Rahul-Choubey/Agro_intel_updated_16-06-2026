"""AgroIntel backend tests — covers auth, reference data, molecules, ESG,
recommendations, stock, ask, and admin endpoints under /api/v1.
"""
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://confident-jennings-5.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api/v1"

ANALYST = {"email": "analyst@agrointel.in", "password": "Analyst@123"}
ADMIN = {"email": "admin@agrointel.in", "password": "Admin@123"}


# ---------- Fixtures ----------
@pytest.fixture(scope="session")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="session")
def analyst_token(session):
    r = session.post(f"{API}/auth/login", json=ANALYST, timeout=20)
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture(scope="session")
def admin_token(session):
    r = session.post(f"{API}/auth/login", json=ADMIN, timeout=20)
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture
def analyst_headers(analyst_token):
    return {"Authorization": f"Bearer {analyst_token}"}


@pytest.fixture
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


# ---------- AUTH ----------
class TestAuth:
    def test_login_analyst_success(self, session):
        r = session.post(f"{API}/auth/login", json=ANALYST, timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert d["access_token"] and d["user"]["email"] == ANALYST["email"]
        assert d["user"]["role"] == "analyst"

    def test_login_wrong_password(self, session):
        r = session.post(f"{API}/auth/login",
                         json={"email": ANALYST["email"], "password": "wrong"}, timeout=20)
        assert r.status_code == 401

    def test_me_with_token(self, session, analyst_headers):
        r = session.get(f"{API}/auth/me", headers=analyst_headers, timeout=20)
        assert r.status_code == 200
        assert r.json()["email"] == ANALYST["email"]

    def test_register_new_and_duplicate(self, session):
        email = f"TEST_user_{uuid.uuid4().hex[:8]}@agrointel.in"
        body = {"email": email, "password": "Passw0rd!", "full_name": "Test", "company": "T"}
        r = session.post(f"{API}/auth/register", json=body, timeout=20)
        assert r.status_code == 200
        # backend lowercases emails
        assert r.json()["user"]["email"] == email.lower()
        # duplicate
        r2 = session.post(f"{API}/auth/register", json=body, timeout=20)
        assert r2.status_code == 400


# ---------- REFERENCE DATA ----------
class TestReference:
    def test_districts(self, session):
        r = session.get(f"{API}/districts", timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 13
        assert any(d["district_name"] == "Bathinda" for d in rows)


# ---------- MOLECULES ----------
class TestMolecules:
    def test_list_molecules(self, session):
        r = session.get(f"{API}/molecules", timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 35
        assert all("eu_status" in m for m in rows)

    def test_filter_category(self, session):
        r = session.get(f"{API}/molecules", params={"category": "Insecticide"}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) > 0 and all(m["category"] == "Insecticide" for m in rows)

    def test_search_imidacloprid(self, session):
        r = session.get(f"{API}/molecules", params={"search": "Imidacloprid"}, timeout=20)
        assert r.status_code == 200
        assert any(m["ai_name"] == "Imidacloprid" for m in r.json())

    def test_get_chlorpyrifos(self, session):
        r = session.get(f"{API}/molecules/5", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert d["molecule"]["ai_name"] == "Chlorpyrifos"
        assert isinstance(d["products"], list) and len(d["products"]) >= 1
        assert isinstance(d["regulatory_status"], list) and len(d["regulatory_status"]) >= 4
        assert isinstance(d["applicable_pests"], list)

    def test_consumption_breakdowns(self, session):
        r = session.get(f"{API}/molecules/1/consumption", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert "by_district" in d and "by_crop" in d
        # sorted desc by value
        bd = [x["value"] for x in d["by_district"]]
        assert bd == sorted(bd, reverse=True)

    def test_forecast_aggregated(self, session):
        r = session.get(f"{API}/molecules/1/forecast", timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 12
        assert all("predicted_volume" in x for x in rows)

    def test_forecast_per_district(self, session):
        r = session.get(f"{API}/molecules/1/forecast", params={"district_id": 9}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 12
        assert all(x.get("lower_ci") is not None and x.get("upper_ci") is not None for x in rows)


# ---------- MAPS ----------
class TestMaps:
    def test_consumption_map(self, session):
        r = session.get(f"{API}/consumption/map", params={"metric": "value"}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 12
        assert all({"value", "lat", "lng"}.issubset(x) for x in rows)

    def test_pest_risk_map(self, session):
        r = session.get(f"{API}/pest-risk/map", timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 12
        levels = {"LOW", "MODERATE", "HIGH", "SEVERE"}
        assert all(x["risk_level"] in levels for x in rows)


# ---------- ESG ----------
class TestESG:
    def test_esg_red_chlorpyrifos_eu(self, session):
        r = session.get(f"{API}/esg/score", params={"ai_id": 5, "market": "EU"}, timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert d["decision"] == "RED"
        codes = {x.get("rule_code") for x in d.get("rules_fired", [])}
        # spec expects these to be in fired set
        assert "EU_BANNED" in codes
        assert "PAN_HHP" in codes
        assert "INDIA_RESTRICTED" in codes

    def test_esg_green_pymetrozine(self, session):
        r = session.get(f"{API}/esg/score", params={"ai_id": 13, "market": "EU"}, timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert d["decision"] == "GREEN"
        assert d["rules_fired"] == []

    def test_portfolio_audit(self, session):
        r = session.get(f"{API}/esg/portfolio-audit",
                        params={"ai_ids": "1,5,13,17", "market": "EU"}, timeout=20)
        assert r.status_code == 200
        d = r.json()
        for k in ("green", "amber", "red", "pct_green", "pct_amber", "pct_red", "items"):
            assert k in d
        assert len(d["items"]) == 4

    def test_esg_log_requires_auth(self, session):
        r = session.post(f"{API}/esg/log",
                         json={"ai_id": 5, "target_market": "EU", "decision": "RED", "rules_fired": []},
                         timeout=20)
        assert r.status_code in (401, 403)

    def test_esg_log_inserts(self, session, analyst_headers):
        r = session.post(f"{API}/esg/log",
                         headers=analyst_headers,
                         json={"ai_id": 5, "target_market": "EU", "decision": "RED", "rules_fired": [{"rule_code": "EU_BANNED"}]},
                         timeout=20)
        assert r.status_code == 200
        assert r.json()["status"] == "logged"


# ---------- RECOMMENDATIONS ----------
class TestRecs:
    def test_stock_recs_sorted(self, session):
        r = session.get(f"{API}/stock/recommendations", params={"ai_id": 1}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == 12
        scores = [x["priority_score"] for x in rows]
        assert scores == sorted(scores, reverse=True)
        assert all(x["action"] in ("ACT_NOW", "MONITOR", "HOLD") for x in rows)

    def test_pest_molecule_recs(self, session):
        r = session.get(f"{API}/recommend/molecules", params={"pest_id": 1, "crop_id": 1}, timeout=20)
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) >= 3
        ranks = [x["rank"] for x in rows]
        assert ranks == sorted(ranks)
        for x in rows:
            assert "efficacy_pct" in x and "esg_score" in x and "rationale" in x
            assert x.get("ai_name") and x.get("category")


# ---------- ASK ----------
class TestAsk:
    def test_ask_top_molecules(self, session, analyst_headers):
        r = session.post(f"{API}/ask",
                         headers=analyst_headers,
                         json={"question": "Top 5 molecules in Bathinda by value"},
                         timeout=60)
        assert r.status_code == 200
        d = r.json()
        # Should not 500. If LLM fails, fallback to unknown is acceptable.
        assert "intent" in d
        # Best case
        if d["intent"] == "top_molecules_in_district":
            assert d.get("chart_type") == "bar"
            assert isinstance(d.get("data"), list)

    def test_ask_esg_check(self, session, analyst_headers):
        r = session.post(f"{API}/ask",
                         headers=analyst_headers,
                         json={"question": "Is Chlorpyrifos safe for EU export?"},
                         timeout=60)
        assert r.status_code == 200
        assert "intent" in r.json()

    def test_ask_requires_auth(self, session):
        r = session.post(f"{API}/ask", json={"question": "hello"}, timeout=20)
        assert r.status_code in (401, 403)


# ---------- ADMIN ----------
class TestAdmin:
    def test_analyst_forbidden(self, session, analyst_headers):
        r = session.get(f"{API}/admin/counts", headers=analyst_headers, timeout=20)
        assert r.status_code == 403

    def test_admin_counts(self, session, admin_headers):
        r = session.get(f"{API}/admin/counts", headers=admin_headers, timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert d["districts"] == 13
        assert d["active_ingredients"] == 35
