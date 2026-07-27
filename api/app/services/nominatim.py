"""Thin client for the Nominatim geocoder (forward and reverse)."""
import httpx

from ..config import settings

HEADERS = {"User-Agent": "RouteWise/0.1 (local dev)"}


async def search(query: str, limit: int = 5) -> list[dict]:
    """Forward geocode: free-text query -> candidate places."""
    params = {"q": query, "format": "jsonv2", "limit": limit}
    async with httpx.AsyncClient(timeout=settings.request_timeout_s) as client:
        resp = await client.get(
            f"{settings.nominatim_url}/search", params=params, headers=HEADERS
        )
    resp.raise_for_status()
    return [
        {
            "name": item["display_name"],
            "lat": float(item["lat"]),
            "lon": float(item["lon"]),
            "type": item.get("type"),
        }
        for item in resp.json()
    ]


async def reverse(lat: float, lon: float) -> dict:
    """Reverse geocode: coordinates -> nearest address (for map clicks)."""
    params = {"lat": lat, "lon": lon, "format": "jsonv2"}
    async with httpx.AsyncClient(timeout=settings.request_timeout_s) as client:
        resp = await client.get(
            f"{settings.nominatim_url}/reverse", params=params, headers=HEADERS
        )
    resp.raise_for_status()
    item = resp.json()
    return {
        "name": item.get("display_name", f"{lat:.5f}, {lon:.5f}"),
        "lat": lat,
        "lon": lon,
    }
