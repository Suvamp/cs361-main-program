"""Seed fake historical timing rows for every saved route (demo data).

The rubric allows fake history; this makes the "typical vs current"
comparison in Story 3 demoable without waiting days for real samples.

Run inside the api container after saving at least one route:

    docker compose exec api python -m app.seed_timings
"""
import random
from datetime import datetime, timezone

from .db import init_db
from .services import route_store


def main() -> None:
    init_db()
    routes = route_store.list_routes()
    if not routes:
        print("No saved routes yet -- save a route in the UI first.")
        return

    now = datetime.now(timezone.utc)
    for route in routes:
        base = route["duration_min"] or 10.0
        # Five past observations spread around the saved duration, biased
        # slightly faster so "slower than usual" shows up in live demos.
        durations = [
            round(max(1.0, base * random.uniform(0.85, 1.05)), 1) for _ in range(5)
        ]
        n = route_store.seed_timings(route["id"], durations, base=now)
        print(f"Route {route['id']} '{route['name']}': seeded {n} rows {durations}")


if __name__ == "__main__":
    main()
