#!/usr/bin/env bash
# Publishes workspace, PostGIS store, layers, DEM and styles through the GeoServer REST API.
# Do the first layer by hand in the web UI (screenshots for the viva), then use this to repeat it.
# Run from the repo root in Git Bash / WSL / Linux / macOS:  bash scripts/geoserver_setup.sh
set -euo pipefail
set -a; source .env; set +a
GS=http://localhost:8080/geoserver/rest
AUTH="$GEOSERVER_ADMIN_USER:$GEOSERVER_ADMIN_PASSWORD"
WS=sg
j() { curl -sS -u "$AUTH" -H 'Content-type: application/json' "$@"; echo; }

j -XPOST -d "{\"workspace\":{\"name\":\"$WS\"}}" $GS/workspaces

j -XPOST -d "{\"dataStore\":{\"name\":\"postgis\",\"connectionParameters\":{\"entry\":[
  {\"@key\":\"host\",\"\$\":\"db\"},{\"@key\":\"port\",\"\$\":\"5432\"},
  {\"@key\":\"database\",\"\$\":\"$POSTGRES_DB\"},{\"@key\":\"user\",\"\$\":\"$POSTGRES_USER\"},
  {\"@key\":\"passwd\",\"\$\":\"$POSTGRES_PASSWORD\"},{\"@key\":\"dbtype\",\"\$\":\"postgis\"},
  {\"@key\":\"schema\",\"\$\":\"public\"},{\"@key\":\"Expose primary keys\",\"\$\":\"true\"}]}}}" \
  $GS/workspaces/$WS/datastores

for t in study_area services buildings; do
  j -XPOST -d "{\"featureType\":{\"name\":\"$t\",\"nativeName\":\"$t\"}}" $GS/workspaces/$WS/datastores/postgis/featuretypes
done

# Styles
curl -sS -u "$AUTH" -XPOST -H 'Content-type: application/vnd.ogc.sld+xml' --data-binary @sld/services_named.sld "$GS/workspaces/$WS/styles?name=services_named"; echo
curl -sS -u "$AUTH" -XPOST -H 'Content-type: application/vnd.ogc.sld+xml' --data-binary @sld/dem_colormap.sld  "$GS/workspaces/$WS/styles?name=dem_colormap"; echo
j -XPUT -d "{\"layer\":{\"defaultStyle\":{\"name\":\"$WS:services_named\"}}}" $GS/layers/$WS:services

# DEM -> coverage store (WMS + WCS)
if [ -f data/raw/dem_area.tif ]; then
  curl -sS -u "$AUTH" -XPUT -H 'Content-type: image/tiff' --data-binary @data/raw/dem_area.tif \
    "$GS/workspaces/$WS/coveragestores/dem/file.geotiff?configure=first&coverageName=dem"; echo
  j -XPUT -d "{\"layer\":{\"defaultStyle\":{\"name\":\"$WS:dem_colormap\"}}}" $GS/layers/$WS:dem
fi
echo "Open http://localhost:8080/geoserver/web/ -> Layer Preview to check."
