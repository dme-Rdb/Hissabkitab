"""
geo.py
Free OpenStreetMap Nominatim geocoding + haversine distance, cached in the
geocode_cache BigQuery table. Direct port of the equivalent block in Code.gs.
"""
import math
import requests

import bigquery_client as bq
from config import TABLES


def geocode_city(city_state):
    if not city_state:
        return None
    cached = bq.find_one(TABLES["GEOCODE_CACHE"], "Place", city_state)
    if cached:
        return {"lat": float(cached["Lat"]), "lng": float(cached["Lng"])}
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"format": "json", "limit": 1, "q": city_state},
            headers={"User-Agent": "HissabKitabCRM/1.0"},
            timeout=6,
        )
        results = resp.json()
        if results:
            lat, lng = float(results[0]["lat"]), float(results[0]["lon"])
            bq.add_record(TABLES["GEOCODE_CACHE"], {"Place": city_state, "Lat": lat, "Lng": lng})
            return {"lat": lat, "lng": lng}
    except Exception:
        pass
    return None


def haversine_km(a, b):
    if not a or not b:
        return 0
    r = 6371
    d_lat = math.radians(b["lat"] - a["lat"])
    d_lng = math.radians(b["lng"] - a["lng"])
    s = (math.sin(d_lat / 2) ** 2
         + math.cos(math.radians(a["lat"])) * math.cos(math.radians(b["lat"])) * math.sin(d_lng / 2) ** 2)
    return round(r * 2 * math.atan2(math.sqrt(s), math.sqrt(1 - s)))


def calc_distance_and_tat(pickup_city_state, drop_city_state):
    a = geocode_city(pickup_city_state)
    b = geocode_city(drop_city_state)
    distance_km = haversine_km(a, b)
    tat_days = math.ceil(distance_km / 400) if distance_km > 0 else 0
    return {"distanceKm": distance_km, "tatDays": tat_days}
