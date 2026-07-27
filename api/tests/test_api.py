"""Tests run without any engines up -- Valhalla is mocked at the service
boundary. That's the payoff of keeping engine clients in services/."""
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.polyline import decode_polyline6

client = TestClient(app)


def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_timing_header_present():
    resp = client.get("/api/health")
    assert "x-response-time-ms" in resp.headers
    assert float(resp.headers["x-response-time-ms"]) >= 0


def test_polyline6_roundtrip_known_value():
    # Encoded form of [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]
    # at 1e-6 precision.
    encoded = "_izlhA~rlgdF_{geC~ywl@_kwzCn`{nI"
    coords = decode_polyline6(encoded)
    assert len(coords) == 3
    lon, lat = coords[0]
    assert abs(lat - 38.5) < 1e-6
    assert abs(lon - (-120.2)) < 1e-6


def test_route_endpoint_returns_geojson():
    fake_feature = {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": [[-117.2, 34.05], [-117.19, 34.06]]},
        "properties": {"distance_km": 1.2, "duration_min": 3.0, "costing": "auto"},
    }
    with patch("app.routers.routing.valhalla.get_route", new=AsyncMock(return_value=fake_feature)):
        resp = client.post("/api/route", json={
            "origin": {"lat": 34.05, "lon": -117.20},
            "destination": {"lat": 34.06, "lon": -117.19},
        })
    assert resp.status_code == 200
    body = resp.json()
    assert body["geometry"]["type"] == "LineString"
    assert body["properties"]["distance_km"] == 1.2


def test_route_rejects_invalid_latitude():
    resp = client.post("/api/route", json={
        "origin": {"lat": 999, "lon": -117.20},
        "destination": {"lat": 34.06, "lon": -117.19},
    })
    assert resp.status_code == 422


# --- Story 2: Save route (db mocked at the service boundary) -------------

SAVE_PAYLOAD = {
    "name": "Home to campus",
    "origin": {"name": "Redlands", "lat": 34.05, "lon": -117.20},
    "destination": {"name": "Riverside", "lat": 33.98, "lon": -117.37},
    "coordinates": [[-117.20, 34.05], [-117.30, 34.00], [-117.37, 33.98]],
    "distance_km": 21.4,
    "duration_min": 18.2,
}

SAVED_SUMMARY = {
    "id": 1,
    "name": "Home to campus",
    "origin": SAVE_PAYLOAD["origin"],
    "destination": SAVE_PAYLOAD["destination"],
    "distance_km": 21.4,
    "duration_min": 18.2,
    "created_at": "2026-07-26T12:00:00+00:00",
}


def test_save_route_persists_and_returns_summary():
    with patch("app.routers.saved_routes.route_store.create_route",
               return_value=SAVED_SUMMARY) as create:
        resp = client.post("/api/routes", json=SAVE_PAYLOAD)
    assert resp.status_code == 201
    assert resp.json()["id"] == 1
    assert resp.json()["name"] == "Home to campus"
    create.assert_called_once()
    assert create.call_args.kwargs["name"] == "Home to campus"


def test_save_route_rejects_blank_name():
    payload = {**SAVE_PAYLOAD, "name": "   "}
    resp = client.post("/api/routes", json=payload)
    assert resp.status_code == 422


def test_save_route_rejects_single_point_geometry():
    payload = {**SAVE_PAYLOAD, "coordinates": [[-117.20, 34.05]]}
    resp = client.post("/api/routes", json=payload)
    assert resp.status_code == 422


def test_list_routes():
    with patch("app.routers.saved_routes.route_store.list_routes",
               return_value=[SAVED_SUMMARY]):
        resp = client.get("/api/routes")
    assert resp.status_code == 200
    assert [r["name"] for r in resp.json()] == ["Home to campus"]


def test_get_saved_route_returns_feature():
    feature = {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": SAVE_PAYLOAD["coordinates"]},
        "properties": SAVED_SUMMARY,
    }
    with patch("app.routers.saved_routes.route_store.get_route",
               return_value=feature):
        resp = client.get("/api/routes/1")
    assert resp.status_code == 200
    assert resp.json()["geometry"]["type"] == "LineString"
    assert resp.json()["properties"]["name"] == "Home to campus"


def test_get_saved_route_404():
    from app.services.route_store import RouteNotFound
    with patch("app.routers.saved_routes.route_store.get_route",
               side_effect=RouteNotFound("Saved route 99 not found")):
        resp = client.get("/api/routes/99")
    assert resp.status_code == 404


def test_delete_saved_route():
    with patch("app.routers.saved_routes.route_store.delete_route") as delete:
        resp = client.delete("/api/routes/1")
    assert resp.status_code == 204
    delete.assert_called_once_with(1)


def test_delete_saved_route_404():
    from app.services.route_store import RouteNotFound
    with patch("app.routers.saved_routes.route_store.delete_route",
               side_effect=RouteNotFound("Saved route 99 not found")):
        resp = client.delete("/api/routes/99")
    assert resp.status_code == 404


# --- Story 3: View route timing ------------------------------------------

def test_timing_reroutes_records_and_compares():
    feature = {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": SAVE_PAYLOAD["coordinates"]},
        "properties": SAVED_SUMMARY,
    }
    fresh = {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": SAVE_PAYLOAD["coordinates"]},
        "properties": {"distance_km": 21.4, "duration_min": 22.5, "costing": "auto"},
    }
    timing = {
        "route_id": 1, "current_min": 22.5, "typical_min": 18.0,
        "delta_min": 4.5, "samples": 5,
    }
    with patch("app.routers.saved_routes.route_store.get_route",
               return_value=feature), \
         patch("app.routers.saved_routes.valhalla.get_route",
               new=AsyncMock(return_value=fresh)) as reroute, \
         patch("app.routers.saved_routes.route_store.record_timing",
               return_value=timing) as record:
        resp = client.get("/api/routes/1/timing")
    assert resp.status_code == 200
    body = resp.json()
    assert body["current_min"] == 22.5
    assert body["typical_min"] == 18.0
    assert body["delta_min"] == 4.5
    # Re-routed the saved endpoints, then recorded the fresh duration.
    assert reroute.call_args.kwargs["origin"] == (34.05, -117.20)
    record.assert_called_once_with(1, 22.5)


def test_timing_404_for_unknown_route():
    from app.services.route_store import RouteNotFound
    with patch("app.routers.saved_routes.route_store.get_route",
               side_effect=RouteNotFound("Saved route 99 not found")):
        resp = client.get("/api/routes/99/timing")
    assert resp.status_code == 404
