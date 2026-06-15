"""Live weather (Open-Meteo) + rules-based pest-risk engine for AgroIntel.

- All Open-Meteo calls are made server-side (no API key, no browser CORS).
- Results cached ~6h to avoid hammering the API.
- Pest risk is a DISEASE-TRIANGLE rules engine (weather x crop-stage x month),
  NOT a consumption forecast and NOT machine learning. Labelled as a live signal.
"""
import asyncio
import logging
import time
from datetime import datetime

import httpx

from .model_data import DISTRICT_COORDS, title_district, normalize_district

logger = logging.getLogger("agrointel.weather")

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
CACHE_TTL_SECONDS = 6 * 60 * 60  # 6 hours

# module-level cache: { district_key: (timestamp, payload) }
_cache: dict = {}
_lock = asyncio.Lock()

# ---- Pest rules (disease-triangle) ----
# temp_ideal: (lo, hi) °C ; humidity rule ; months: peak months ; moisture_loving nudge
PESTS = [
    {
        "pest": "Brown Plant Hopper",
        "crops": ["Rice", "Basmati Rice"],
        "temp_ideal": (25, 33),
        "humidity": {"type": "min", "value": 80},
        "months": [8, 9, 10],
        "moisture_loving": True,
        "molecules": ["Pymetrozine", "Dinotefuran", "Buprofezin", "Imidacloprid"],
    },
    {
        "pest": "Whitefly",
        "crops": ["Cotton", "Tomato"],
        "temp_ideal": (27, 38),
        "humidity": {"type": "range", "value": (50, 75)},
        "months": [7, 8, 9],
        "moisture_loving": False,
        "molecules": ["Diafenthiuron", "Pymetrozine", "Flonicamid", "Spiromesifen"],
    },
    {
        "pest": "Pink Bollworm",
        "crops": ["Cotton"],
        "temp_ideal": (25, 35),
        "humidity": {"type": "min", "value": 60},
        "months": [8, 9, 10, 11],
        "moisture_loving": False,
        "molecules": ["Chlorantraniliprole", "Emamectin benzoate", "Spinosad"],
    },
    {
        "pest": "Yellow Stem Borer",
        "crops": ["Rice", "Basmati Rice"],
        "temp_ideal": (26, 32),
        "humidity": {"type": "min", "value": 75},
        "months": [7, 8, 9],
        "moisture_loving": True,
        "molecules": ["Chlorantraniliprole", "Cartap Hydrochloride", "Fipronil"],
    },
    {
        "pest": "Aphids",
        "crops": ["Mustard", "Wheat"],
        "temp_ideal": (15, 25),
        "humidity": {"type": "min", "value": 60},
        "months": [12, 1, 2],
        "moisture_loving": False,
        "molecules": ["Imidacloprid", "Thiamethoxam", "Acetamiprid"],
    },
]


def _level(score: float) -> str:
    if score >= 7.5:
        return "SEVERE"
    if score >= 5:
        return "HIGH"
    if score >= 3:
        return "MODERATE"
    return "LOW"


def _temp_score(temp, lo, hi):
    """0-4 points. Full inside ideal band, graceful decay outside."""
    if temp is None:
        return 0.0
    if lo <= temp <= hi:
        return 4.0
    dist = (lo - temp) if temp < lo else (temp - hi)
    return max(0.0, 4.0 - dist * 0.8)  # ~1 point lost per 1.25°C outside


def _humidity_score(hum, rule):
    """0-3 points."""
    if hum is None:
        return 0.0
    if rule["type"] == "min":
        thr = rule["value"]
        if hum >= thr:
            return 3.0
        return max(0.0, 3.0 - (thr - hum) * 0.15)  # decay below threshold
    else:  # range
        lo, hi = rule["value"]
        if lo <= hum <= hi:
            return 3.0
        dist = (lo - hum) if hum < lo else (hum - hi)
        return max(0.0, 3.0 - dist * 0.15)


def _month_score(month, peak_months):
    """0-2 points. Full in peak, 1 for adjacent month, else 0."""
    if month in peak_months:
        return 2.0
    adj = {(m % 12) + 1 for m in peak_months} | {((m - 2) % 12) + 1 for m in peak_months}
    if month in adj:
        return 1.0
    return 0.0


def _moisture_nudge(soil_moisture, moisture_loving):
    """0-1 point for moisture-loving pests when soil is wet."""
    if not moisture_loving or soil_moisture is None:
        return 0.0
    # Open-Meteo soil_moisture_0_to_7cm is m³/m³ (~0.0-0.5). >0.30 is wet.
    return min(1.0, max(0.0, (soil_moisture - 0.20) / 0.15))


def compute_pest_risk(weather: dict, month: int) -> list:
    """Return ranked pest-risk signals for one district given live weather + month."""
    temp = weather.get("temp_avg")
    hum = weather.get("humidity_avg")
    soil = weather.get("soil_moisture")
    signals = []
    for p in PESTS:
        s = (
            _temp_score(temp, *p["temp_ideal"])
            + _humidity_score(hum, p["humidity"])
            + _month_score(month, p["months"])
            + _moisture_nudge(soil, p["moisture_loving"])
        )
        score = round(min(10.0, s), 1)
        signals.append({
            "pest": p["pest"],
            "risk_score": score,
            "risk_level": _level(score),
            "recommended_molecules": p["molecules"],
            "affected_crops": p["crops"],
        })
    signals.sort(key=lambda x: x["risk_score"], reverse=True)
    return signals


async def _fetch_open_meteo(client: httpx.AsyncClient, lat: float, lng: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lng,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,relative_humidity_2m_max",
        "hourly": "soil_moisture_0_to_7cm",
        "past_days": 7,
        "forecast_days": 7,
        "timezone": "auto",
    }
    r = await client.get(OPEN_METEO_URL, params=params)
    r.raise_for_status()
    return r.json()


def _summarize_weather(raw: dict) -> dict:
    """Reduce Open-Meteo payload to the inputs the pest engine needs (recent ~7 days)."""
    daily = raw.get("daily", {}) or {}
    tmax = daily.get("temperature_2m_max", []) or []
    tmin = daily.get("temperature_2m_min", []) or []
    precip = daily.get("precipitation_sum", []) or []
    rh = daily.get("relative_humidity_2m_max", []) or []
    hourly = raw.get("hourly", {}) or {}
    soil = [v for v in (hourly.get("soil_moisture_0_to_7cm", []) or []) if v is not None]

    # use the most recent ~7 days (last 7 daily entries up to "today")
    def _avg(arr, n=7):
        arr = [a for a in arr if a is not None]
        if not arr:
            return None
        tail = arr[-n:]
        return round(sum(tail) / len(tail), 1)

    temp_avg = None
    tmax_a, tmin_a = _avg(tmax), _avg(tmin)
    if tmax_a is not None and tmin_a is not None:
        temp_avg = round((tmax_a + tmin_a) / 2, 1)
    elif tmax_a is not None:
        temp_avg = tmax_a

    rain_7d = None
    pr = [p for p in precip if p is not None]
    if pr:
        rain_7d = round(sum(pr[-7:]), 1)

    soil_avg = round(sum(soil[-72:]) / len(soil[-72:]), 3) if soil else None

    return {
        "temp_avg": temp_avg,
        "temp_max": tmax_a,
        "temp_min": tmin_a,
        "humidity_avg": _avg(rh),
        "rain_7d_mm": rain_7d,
        "soil_moisture": soil_avg,
    }


async def get_district_weather(district_key: str) -> dict:
    """Fetch + cache live weather for one district (canonical model key)."""
    coords = DISTRICT_COORDS.get(district_key)
    if not coords:
        return None
    now = time.time()
    cached = _cache.get(district_key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS:
        return cached[1]
    async with _lock:
        cached = _cache.get(district_key)
        if cached and (time.time() - cached[0]) < CACHE_TTL_SECONDS:
            return cached[1]
        lat, lng = coords
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                raw = await _fetch_open_meteo(client, lat, lng)
            weather = _summarize_weather(raw)
            weather["lat"] = lat
            weather["lng"] = lng
            weather["fetched_at"] = datetime.utcnow().isoformat() + "Z"
            _cache[district_key] = (time.time(), weather)
            return weather
        except Exception as e:
            logger.warning("Open-Meteo fetch failed for %s: %s", district_key, e)
            if cached:
                return cached[1]
            return {"error": str(e), "lat": lat, "lng": lng}


async def get_district_pest_risk(district_key: str) -> dict:
    """Live weather + computed pest risk for one district."""
    weather = await get_district_weather(district_key)
    month = datetime.now().month
    if not weather or weather.get("error"):
        return {
            "district": district_key,
            "district_title": title_district(district_key),
            "weather": weather,
            "month": month,
            "signals": [],
            "error": weather.get("error") if weather else "no coords",
        }
    signals = compute_pest_risk(weather, month)
    return {
        "district": district_key,
        "district_title": title_district(district_key),
        "weather": weather,
        "month": month,
        "signals": signals,
        "max_risk": signals[0]["risk_score"] if signals else 0,
        "max_level": signals[0]["risk_level"] if signals else "LOW",
    }


async def get_all_pest_risk() -> list:
    """Concurrent live pest-risk for all 21 districts."""
    keys = list(DISTRICT_COORDS.keys())
    results = await asyncio.gather(*[get_district_pest_risk(k) for k in keys])
    return list(results)
