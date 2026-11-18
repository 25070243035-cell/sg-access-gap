# Who can't walk to care? – a Web GIS access-gap map for Singapore

**Public map:** https://YOUR-GITHUB-USERNAME.github.io/YOUR-REPO/   <!-- put the live URL here (assignment rule) -->

Planning question: *which residents of my area cannot reach a healthcare service on foot within 15 minutes (1.2 km at 4.8 km/h), and why?*
Area: Toa Payoh + Bishan + Novena (Singapore) · Service: healthcare (hospital, clinic, doctors, pharmacy, dentist) · CRS for metric work: EPSG:32648 (UTM 48N) · Threshold: 15 min, urban.

Built on my earlier *Nearby Services WebGIS* (Leaflet + Flask + PostGIS + GeoServer, 16,487 services): <!-- link to old repo -->.
That project answered "what is near me?" by straight-line distance. This one asks "who is left out, and why?" using real walking distance on the OSM street network.

## Architecture
```
OSM (osmnx) ─► analysis/*.py ─► PostGIS ─┬─► GeoServer  (WMS, WFS, WCS DEM, SLD)
SRTM DEM, WorldPop ─┘                    ├─► pg_tileserv   (MVT vector tiles)
                                         ├─► pg_featureserv (OGC API – Features)
                                         └─► export ─► tippecanoe ─► access.pmtiles ─► GitHub Pages (no server)
client/ (MapLibre GL JS) reads either stack; Docker (multi-stage) ─► kind (PostGIS StatefulSet + client Deployment)
```

## Run the local stack (from this README alone)
Prerequisites: Docker Desktop, Python 3.11+, Node 20+, Git. Optional: kind + kubectl, tippecanoe (WSL on Windows).

```bash
cp .env.example .env                       # choose your own passwords
docker compose up -d                       # PostGIS, GeoServer, pg_tileserv, pg_featureserv
docker compose ps                          # all four healthy  -> setup-checkpoint screenshot
# GeoServer admin page: http://localhost:8080/geoserver/web/

python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r analysis/requirements.txt
# put your URA planning-area polygons in data/area.geojson (and subzones in data/subzones.geojson), see config.yaml
python analysis/01_download_osm.py         # area, services, buildings, walking network  (~5-10 min)
python analysis/00_get_rasters.py          # DEM + WorldPop, clipped
python analysis/02_load_postgis.py         # PostGIS tables + UTM copies + indexes
docker compose restart pg_tileserv pg_featureserv
python analysis/03_run_analysis.py         # isochrones, H3, coverage, Q6-Q8 numbers  (~10-20 min)
bash scripts/geoserver_setup.sh            # workspace sg, layers, DEM, styles
docker compose restart pg_tileserv pg_featureserv

cd client && npm install && npm run dev    # http://localhost:5173  (server mode)
```
| Endpoint | URL |
|---|---|
| WMS | http://localhost:8080/geoserver/sg/wms?service=WMS&version=1.3.0&request=GetCapabilities |
| WFS | http://localhost:8080/geoserver/sg/ows?service=WFS&version=2.0.0&request=GetCapabilities |
| Vector tiles | http://localhost:7800/ |
| OGC API – Features | http://localhost:9000/ |

## Static public site (free)
```bash
python analysis/04_export_geojson.py && bash scripts/make_pmtiles.sh   # -> client/public/data/access.pmtiles
git add -A && git commit -m "Add PMTiles" && git push                  # GitHub Actions deploys to Pages
```
Repo settings → Pages → Source: **GitHub Actions**.

## Kubernetes (local, kind)
```bash
bash scripts/k8s_up.sh && kubectl port-forward svc/client 8081:80      # http://localhost:8081/?mode=static
```

## Repository map
`study/` notes · `sql/` every SQL script · `sld/` styles · `analysis/` Python pipeline · `client/` MapLibre app + Dockerfile · `k8s/` manifests · `.github/workflows/` CI/CD · `ANSWERS.md` evidence for Q1–Q12.

## Sources and tools used
<!-- List EVERYTHING you relied on: OSMnx docs, PostGIS manual, GeoServer manual, H3 docs, MapLibre examples, PMTiles docs,
     Kartoza/pramsey Docker images, tutorials, and any AI assistance. Data: OpenStreetMap (ODbL), data.gov.sg (URA boundaries), SRTM, WorldPop. -->

## Debugging log
<!-- Required: one thing that broke, the log/console lines that showed the cause, the fix. Examples that really happen:
 - pg_tileserv shows no layers -> started before tables existed -> `docker compose restart pg_tileserv`
 - GeoServer cannot connect to PostGIS -> host was `localhost` instead of the service name `db`
 - port 5432 already in use (earlier project's PostgreSQL) -> mapped host port 5433 -->
