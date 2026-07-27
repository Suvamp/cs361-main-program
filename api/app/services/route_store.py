"""Persistence service for saved routes and their timing history.

Routers never touch SQLAlchemy sessions directly -- this module is the
service boundary for the database, the same way valhalla.py is for the
routing engine. Tests mock these functions.
"""
from datetime import datetime

from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import LineString

from ..db import SessionLocal
from ..models import RouteTiming, SavedRoute


class RouteNotFound(Exception):
    pass


def _summary(route: SavedRoute) -> dict:
    return {
        "id": route.id,
        "name": route.name,
        "origin": {
            "name": route.origin_name,
            "lat": route.origin_lat,
            "lon": route.origin_lon,
        },
        "destination": {
            "name": route.destination_name,
            "lat": route.destination_lat,
            "lon": route.destination_lon,
        },
        "distance_km": route.distance_km,
        "duration_min": route.duration_min,
        "created_at": route.created_at.isoformat() if route.created_at else None,
    }


def _feature(route: SavedRoute) -> dict:
    coords = list(to_shape(route.geom).coords)
    return {
        "type": "Feature",
        "geometry": {
            "type": "LineString",
            "coordinates": [[lon, lat] for lon, lat in coords],
        },
        "properties": _summary(route),
    }


def create_route(
    name: str,
    origin: dict,
    destination: dict,
    coordinates: list[list[float]],
    distance_km: float,
    duration_min: float,
) -> dict:
    """Save a route. coordinates are GeoJSON [lon, lat] pairs."""
    with SessionLocal() as session:
        route = SavedRoute(
            name=name,
            origin_name=origin["name"],
            origin_lat=origin["lat"],
            origin_lon=origin["lon"],
            destination_name=destination["name"],
            destination_lat=destination["lat"],
            destination_lon=destination["lon"],
            distance_km=distance_km,
            duration_min=duration_min,
            geom=from_shape(LineString(coordinates), srid=4326),
        )
        session.add(route)
        session.commit()
        session.refresh(route)
        return _summary(route)


def list_routes() -> list[dict]:
    with SessionLocal() as session:
        routes = (
            session.query(SavedRoute).order_by(SavedRoute.created_at.desc()).all()
        )
        return [_summary(r) for r in routes]


def get_route(route_id: int) -> dict:
    with SessionLocal() as session:
        route = session.get(SavedRoute, route_id)
        if route is None:
            raise RouteNotFound(f"Saved route {route_id} not found")
        return _feature(route)


def delete_route(route_id: int) -> None:
    with SessionLocal() as session:
        route = session.get(SavedRoute, route_id)
        if route is None:
            raise RouteNotFound(f"Saved route {route_id} not found")
        session.delete(route)
        session.commit()


def record_timing(route_id: int, duration_min: float) -> dict:
    """Record one observed duration and compare it to the recorded history.

    "Typical" is the average of durations recorded BEFORE this observation,
    so the new reading never dilutes its own baseline.
    """
    with SessionLocal() as session:
        route = session.get(SavedRoute, route_id)
        if route is None:
            raise RouteNotFound(f"Saved route {route_id} not found")

        history = [t.duration_min for t in route.timings]
        session.add(RouteTiming(route_id=route_id, duration_min=duration_min))
        session.commit()

        typical = round(sum(history) / len(history), 1) if history else None
        return {
            "route_id": route_id,
            "current_min": round(duration_min, 1),
            "typical_min": typical,
            "delta_min": round(duration_min - typical, 1) if typical is not None else None,
            "samples": len(history),
        }


def seed_timings(route_id: int, durations: list[float], base: datetime) -> int:
    """Insert fake historical rows (demo seeding only)."""
    from datetime import timedelta

    with SessionLocal() as session:
        route = session.get(SavedRoute, route_id)
        if route is None:
            raise RouteNotFound(f"Saved route {route_id} not found")
        for i, d in enumerate(durations):
            session.add(RouteTiming(
                route_id=route_id,
                duration_min=d,
                recorded_at=base - timedelta(days=len(durations) - i),
            ))
        session.commit()
        return len(durations)
