# RouteWise

Map-based navigation and route intelligence, built with a fully open-source
geospatial stack. A portfolio project spanning software engineering
(FastAPI, Docker, tests, CI), data science (travel-time modeling and anomaly
detection, coming in Phase 3+), and GIS (OSM, Valhalla, Nominatim, PostGIS,
MapLibre).

## Architecture

One React frontend talks to one FastAPI service, which orchestrates three
off-the-shelf engines. Everything runs locally via Docker Compose.

| Service   | Role            | Port | Notes                                    |
|-----------|-----------------|------|------------------------------------------|
| frontend  | MapLibre map UI | 5173 | Vite dev server (run outside Docker)     |
| api       | Orchestration   | 8000 | FastAPI; the only entry point            |
| valhalla  | Routing engine  | 8002 | Builds tiles from the OSM clip on boot   |
| nominatim | Geocoding       | 8080 | Imports the same clip on first boot      |
| postgis   | Spatial storage | 5432 | Wired now, used from Phase 2 (Save route)|

Region: Inland Empire clip of Geofabrik's SoCal extract
(bbox -117.95,33.65 to -116.75,34.35) for fast iteration. Swap to the full
SoCal extract later by re-running the engines against `socal-latest.osm.pbf`.

## Quick start

```bash
# 1. Fetch and clip OSM data (~1 GB download, one-time)
./scripts/fetch_data.sh

# 2. Start the engines + API. First boot builds Valhalla tiles and
#    imports Nominatim data -- give it several minutes on the IE clip.
docker compose up --build

# 3. In a second terminal, start the frontend
cd frontend && npm install && npm run dev
# open http://localhost:5173
```

Sanity checks while things boot:

```bash
curl http://localhost:8002/status                          # Valhalla ready?
curl "http://localhost:8080/search?q=Redlands&format=jsonv2" | head -c 300
curl http://localhost:8000/api/health
```

## Running tests

```bash
cd api
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

Tests mock the engines at the service boundary, so no containers need to be
running.

## Sprint 1 backlog (from CS361 planning)

| Story             | Quality attribute | Phase | Status |
|-------------------|-------------------|-------|--------|
| Get directions    | Responsiveness    | 1     | Done   |
| Save route        | Usability         | 2     | Done   |
| View route timing | Accuracy          | 3     | Done   |

Saved routes live in PostGIS (`saved_routes` + `route_timings` tables,
created automatically at API startup). Endpoints: `POST/GET /api/routes`,
`GET/DELETE /api/routes/{id}`, and `GET /api/routes/{id}/timing`, which
re-routes the saved origin/destination, records the fresh duration, and
compares it to the average of the recorded history.

To make the timing comparison demoable without waiting days for real
samples, seed fake history after saving at least one route:

```bash
docker compose exec api python -m app.seed_timings
```

Responsiveness is measured, not assumed: every API response carries an
`X-Response-Time-Ms` header, and the UI shows client- and server-side
latency for each route request.

## Roadmap

- **Phase 0** -- data pipeline + engines answering raw queries (this repo boots)
- **Phase 1** -- Get directions: geocode, route, render (current)
- **Phase 2** -- Save route: PostGIS schema, CRUD, saved-routes UI
- **Phase 3** -- View route timing: collector worker + Caltrans PeMS ingest
- **Phase 4** -- Route intelligence: anomaly detection, ETA modeling
- **Phase 5** -- Hardening: CI, coverage, cloud-portability audit
