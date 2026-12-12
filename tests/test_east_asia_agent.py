import os
import sys
from datetime import date, timedelta
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app import providers

client = TestClient(app)


def test_east_asia_airports_and_offers():
    airports = providers.fetch_east_asia_airports()
    assert len(airports) == 9
    codes = {a["code"] for a in airports}
    assert {"NRT","KIX","ICN","TPE","HKG","OKA","CTS","FUK","PUS"} == codes
    offers = providers.fetch_east_asia("NRT", date.today(), date.today() + timedelta(days=3), 200.0)
    assert isinstance(offers, list)
    if offers:
        assert all(o["provider"] == "east_asia" for o in offers)
        assert all(35 <= o["price"] <= 165 for o in offers)


def test_agent_plan_returns_multi_stop_itineraries_within_budget():
    body = {
        "origin": "NRT",
        "start_date": (date.today() + timedelta(days=14)).isoformat(),
        "end_date": (date.today() + timedelta(days=21)).isoformat(),
        "budget_eur": 500.0,
        "stops": 3,
        "theme": "any",
    }
    r = client.post("/api/agent/plan", json=body)
    assert r.status_code == 200
    data = r.json()
    assert "itineraries" in data
    assert len(data["itineraries"]) >= 1
    for it in data["itineraries"]:
        assert it["total_price"] <= 500.0 + 1e-9
        assert "legs" in it and len(it["legs"]) >= 1
        assert "cities" in it
        assert "booking_steps" in it


def test_agent_plan_theme_filtering():
    body = {
        "origin": "NRT",
        "start_date": (date.today() + timedelta(days=14)).isoformat(),
        "end_date": (date.today() + timedelta(days=21)).isoformat(),
        "budget_eur": 500.0,
        "stops": 2,
        "theme": "island_hop",
    }
    r = client.post("/api/agent/plan", json=body)
    assert r.status_code == 200
    data = r.json()
    for it in data["itineraries"]:
        assert it["theme"] == "island_hop"


def test_agent_plan_booking_urls_present():
    body = {
        "origin": "ICN",
        "start_date": (date.today() + timedelta(days=14)).isoformat(),
        "end_date": (date.today() + timedelta(days=21)).isoformat(),
        "budget_eur": 500.0,
        "stops": 2,
        "theme": "any",
    }
    r = client.post("/api/agent/plan", json=body)
    assert r.status_code == 200
    data = r.json()
    for it in data["itineraries"]:
        for leg in it["legs"]:
            assert leg.get("booking_url")


def test_agent_plan_legs_have_deep_links_and_itineraries_have_route_coords():
    body = {
        "origin": "NRT",
        "start_date": "2026-07-01",
        "end_date": "2026-07-08",
        "budget_eur": 400.0,
        "stops": 2,
        "theme": "any",
    }
    r = client.post("/api/agent/plan", json=body)
    assert r.status_code == 200
    data = r.json()
    assert data["itineraries"]
    it = data["itineraries"][0]
    # route_coords present, ordered along cities, with valid lat/lon
    assert "route_coords" in it
    assert len(it["route_coords"]) == len(it["cities"])
    for coord in it["route_coords"]:
        assert "airport" in coord and "city" in coord
        assert "lat" in coord and "lon" in coord
        assert isinstance(coord["lat"], (int, float))
        assert isinstance(coord["lon"], (int, float))
    # deep_link_url present on every leg, booking_url untouched
    for leg in it["legs"]:
        assert "deep_link_url" in leg
        assert leg["deep_link_url"].startswith("https://www.google.com/travel/flights?q=Flights+from+")
        leg_date = leg["departure_time"][:10]
        assert f"+to+{leg['destination']}+on+{leg_date}" in leg["deep_link_url"]
        assert leg.get("booking_url")

def test_parse_agent_prompt():
    from app.main import _parse_agent_prompt
    parsed = _parse_agent_prompt("From Seoul, island hop under 320 eur, 2 stops")
    assert parsed.get("origin") == "ICN"
    assert parsed.get("budget_eur") == 320.0
    assert parsed.get("theme") == "island_hop"
    assert parsed.get("stops") == 2

    parsed2 = _parse_agent_prompt("Tokyo ramen tour 250 euro 3 cities")
    assert parsed2.get("origin") == "NRT"
    assert parsed2.get("budget_eur") == 250.0
    assert parsed2.get("theme") == "neon_food"
    assert parsed2.get("stops") == 3


def test_city_highlights_and_stay_hours():
    body = {
        "origin": "NRT",
        "start_date": "2026-07-01",
        "end_date": "2026-07-08",
        "budget_eur": 400.0,
        "stops": 2,
        "theme": "any",
    }
    r = client.post("/api/agent/plan", json=body)
    assert r.status_code == 200
    data = r.json()
    assert data["itineraries"]
    it = data["itineraries"][0]
    assert "city_highlights" in it
    assert "stay_hours" in it
    assert len(it["city_highlights"]) == len(it["cities"])
    for h in it["city_highlights"]:
        assert "airport" in h and "city" in h and "highlight" in h
