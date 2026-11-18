#!/usr/bin/env bash
# GeoJSON (python analysis/04_export_geojson.py) -> ONE PMTiles file the static site reads with range requests.
# Needs tippecanoe >= 2.17 (macOS: brew install tippecanoe; Windows: use WSL, then `git clone https://github.com/felt/tippecanoe && make`).
set -euo pipefail
E=data/export
OUT=client/public/data/access.pmtiles
tippecanoe -o "$OUT" --force -Z8 -z16 --drop-densest-as-needed --extend-zooms-if-still-dropping \
  -L hex8:$E/hex_res8.geojson -L hex9:$E/hex_res9.geojson \
  -L services:$E/services.geojson -L isochrone:$E/isochrone.geojson -L buffer:$E/buffer.geojson \
  -L buildings:$E/buildings.geojson
ls -lh "$OUT"
