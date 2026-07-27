"""Thin client for the Valhalla routing engine.

The API layer never speaks Valhalla's JSON dialect directly -- this module
translates between our domain (origin/destination points) and Valhalla's
request/response format. That boundary is what lets tests mock the engine
and lets us swap engines later without touching routers.
"""
import httpx

from ..config import settings
from ..polyline import decode_polyline6


class RoutingError(Exception):
    pass


async def get_route(
    origin: tuple[float, float],
    destination: tuple[float, float],
    costing: str = "auto",
) -> dict:
    """Request a route. Points are (lat, lon). Returns a GeoJSON Feature."""
    payload = {
        "locations": [
            {"lat": origin[0], "lon": origin[1]},
            {"lat": destination[0], "lon": destination[1]},
        ],
        "costing": costing,
        "units": "kilometers",
    }
    async with httpx.AsyncClient(timeout=settings.request_timeout_s) as client:
        resp = await client.post(f"{settings.valhalla_url}/route", json=payload)

    if resp.status_code != 200:
        detail = resp.json().get("error", resp.text) if resp.content else resp.text
        raise RoutingError(f"Valhalla returned {resp.status_code}: {detail}")

    trip = resp.json()["trip"]
    leg = trip["legs"][0]
    summary = trip["summary"]

    return {
        "type": "Feature",
        "geometry": {
            "type": "LineString",
            "coordinates": decode_polyline6(leg["shape"]),
        },
        "properties": {
            "distance_km": round(summary["length"], 2),
            "duration_min": round(summary["time"] / 60, 1),
            "costing": costing,
        },
    }
