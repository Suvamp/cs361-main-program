#!/usr/bin/env bash
# Downloads Geofabrik's SoCal extract and clips it to the Inland Empire
# bounding box for fast local iteration. Rebuild on full SoCal later by
# skipping the clip step and pointing the engines at socal-latest.osm.pbf.
set -euo pipefail
cd "$(dirname "$0")/.."

SOCAL_URL="https://download.geofabrik.de/north-america/us/california/socal-latest.osm.pbf"
SOCAL_PBF="data/osm/socal-latest.osm.pbf"
CLIP_PBF="data/osm/inland-empire.osm.pbf"

# Inland Empire: Ontario/Chino west edge to Yucaipa east edge,
# Lake Elsinore south edge to the San Gabriel foothills.
BBOX="-117.95,33.65,-116.75,34.35"

mkdir -p data/osm data/valhalla

if [ ! -f "$SOCAL_PBF" ]; then
  echo ">> Downloading SoCal extract (~1 GB, one-time)..."
  curl -L -o "$SOCAL_PBF" "$SOCAL_URL"
else
  echo ">> SoCal extract already present, skipping download."
fi

echo ">> Clipping to Inland Empire bbox $BBOX ..."
if command -v osmium >/dev/null 2>&1; then
  osmium extract --bbox "$BBOX" --overwrite -o "$CLIP_PBF" "$SOCAL_PBF"
else
  echo ">> osmium not installed locally; using Docker fallback."
  docker run --rm -v "$(pwd)/data/osm:/data" iboates/osmium \
    extract --bbox "$BBOX" --overwrite -o "/data/inland-empire.osm.pbf" "/data/socal-latest.osm.pbf"
fi

echo ">> Copying clip for Valhalla tile build..."
cp "$CLIP_PBF" data/valhalla/

echo ">> Done. Files:"
ls -lh data/osm data/valhalla
echo ">> Next: docker compose up --build"
