from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from ..services import route_store, valhalla

router = APIRouter(prefix="/api", tags=["saved-routes"])


class PlaceIn(BaseModel):
    name: str = Field(min_length=1, max_length=300)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class SaveRouteRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    origin: PlaceIn
    destination: PlaceIn
    coordinates: list[list[float]] = Field(min_length=2)
    distance_km: float = Field(ge=0)
    duration_min: float = Field(ge=0)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Route name cannot be blank")
        return v


@router.post("/routes", status_code=201)
def save_route(req: SaveRouteRequest) -> dict:
    """User story: "Save route" (quality attribute: Usability)."""
    return route_store.create_route(
        name=req.name,
        origin=req.origin.model_dump(),
        destination=req.destination.model_dump(),
        coordinates=req.coordinates,
        distance_km=req.distance_km,
        duration_min=req.duration_min,
    )


@router.get("/routes")
def list_routes() -> list[dict]:
    return route_store.list_routes()


@router.get("/routes/{route_id}")
def get_route(route_id: int) -> dict:
    try:
        return route_store.get_route(route_id)
    except route_store.RouteNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/routes/{route_id}", status_code=204)
def delete_route(route_id: int) -> None:
    try:
        route_store.delete_route(route_id)
    except route_store.RouteNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/routes/{route_id}/timing")
async def route_timing(route_id: int) -> dict:
    """User story: "View route timing" (quality attribute: Accuracy).

    Re-routes the saved origin/destination for a fresh current duration,
    records it in the timing history, and compares against the average of
    previously recorded durations.
    """
    try:
        saved = route_store.get_route(route_id)
    except route_store.RouteNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    props = saved["properties"]
    try:
        fresh = await valhalla.get_route(
            origin=(props["origin"]["lat"], props["origin"]["lon"]),
            destination=(props["destination"]["lat"], props["destination"]["lon"]),
        )
        current_min = fresh["properties"]["duration_min"]
    except valhalla.RoutingError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    return route_store.record_timing(route_id, current_min)
