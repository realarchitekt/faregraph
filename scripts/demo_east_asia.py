import sys
import os
from datetime import date, timedelta
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def run_plan(body):
    r = client.post("/api/agent/plan", json=body)
    return r.status_code, r.json()


def main():
    today = date.today()
    sd = (today + timedelta(days=14)).isoformat()
    ed = (today + timedelta(days=21)).isoformat()
    presets = ["neon_food", "island_hop", "sakura_sprint"]
    ok = True
    print("East Asia Travel Agent demo")
    print("=" * 60)
    for theme in presets:
        status, data = run_plan({
            "origin": "NRT",
            "start_date": sd,
            "end_date": ed,
            "budget_eur": 400.0,
            "stops": 3,
            "theme": theme,
        })
        n = len(data.get("itineraries", []))
        print(f"theme={theme:14s} status={status} itineraries={n}")
        if n == 0:
            ok = False
    status, data = run_plan({
        "origin": "ICN",
        "start_date": sd,
        "end_date": ed,
        "budget_eur": 400.0,
        "stops": 3,
        "theme": "any",
        "prompt": "From Seoul, island hop under 320 eur, 2 stops",
    })
    n = len(data.get("itineraries", []))
    print(f"prompt='From Seoul, island hop under 320 eur, 2 stops' status={status} itineraries={n}")
    if n == 0:
        ok = False
    if "parsed_intent" in data:
        print("  parsed_intent:", data["parsed_intent"])
    # verify city_highlights and stay_hours
    if data.get("itineraries"):
        it = data["itineraries"][0]
        assert "city_highlights" in it, "missing city_highlights"
        assert "stay_hours" in it, "missing stay_hours"
        print("  city_highlights:", it["city_highlights"])
        print("  stay_hours:", it["stay_hours"])
    print("=" * 60)
    if not ok:
        print("FAIL: at least one request returned 0 itineraries")
        sys.exit(1)
    print("OK: all requests returned itineraries")


if __name__ == "__main__":
    main()
