from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..services import valhalla

router = APIRouter(prefix="/api", tags=["routing"])


class Point(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class RouteRequest(BaseModel):
    origin: Point
    destination: Point
    costing: str = "auto"  # auto | bicycle | pedestrian


@router.post("/route")
async def create_route(req: RouteRequest) -> dict:
    """User story: "Get directions" (quality attribute: Responsiveness)."""
    try:
        return await valhalla.get_route(
            origin=(req.origin.lat, req.origin.lon),
            destination=(req.destination.lat, req.destination.lon),
            costing=req.costing,
        )
    except valhalla.RoutingError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
