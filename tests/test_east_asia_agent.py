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
