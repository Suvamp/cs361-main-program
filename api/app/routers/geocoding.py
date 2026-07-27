from fastapi import APIRouter, HTTPException, Query

from ..services import nominatim

router = APIRouter(prefix="/api", tags=["geocoding"])


@router.get("/geocode")
async def geocode(q: str = Query(min_length=2), limit: int = 5) -> list[dict]:
    """Forward geocode a free-text query to candidate places."""
    results = await nominatim.search(q, limit=limit)
    if not results:
        raise HTTPException(
            status_code=404,
            detail=f"No places found for '{q}' in the loaded region",
        )
    return results


@router.get("/geocode/reverse")
async def reverse_geocode(lat: float, lon: float) -> dict:
    """Reverse geocode a map click to the nearest address."""
    return await nominatim.reverse(lat, lon)
