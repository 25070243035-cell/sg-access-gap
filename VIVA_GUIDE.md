# Viva guide – understand it, then be able to change it

## The one-paragraph story (say this first)
My earlier project found the nearest service by straight-line distance. Here I download OSM healthcare features, buildings and the walking network for Toa Payoh–Bishan–Novena, store them in PostGIS, publish them through GeoServer (WMS/WFS/WCS), pg_tileserv (MVT) and pg_featureserv (OGC API). I then measure real walking distance with Dijkstra on the street graph, compare it with straight-line buffers, aggregate population (WorldPop 100 m) onto H3 hexagons and subzones, and show who is more than 15 minutes (1.2 km) from care. A MapLibre client shows it; one build serves from servers, another from a single PMTiles file on GitHub Pages; PostGIS and the client also run on a local Kubernetes cluster.

## File-by-file: what it does and why
| File | What / why |
|---|---|
| `config.yaml` | single source of truth: area, tags, UTM, speeds. Change here → rerun scripts |
| `docker-compose.yml` | 4 services on network `gis`; they call each other by name (`db`), host port 5433 avoids the old Postgres |
| `analysis/01_download_osm.py` | OSMnx: services (polygons → `representative_point`, dedupe by osm_id and name+coords), buildings (area+500 m), walk graph (area+2 km so edge-of-area residents can use outside services) |
| `sql/01_prepare.sql` | PKs, `geom_utm` (EPSG:32648) because metres need a projected CRS, GiST indexes |
| `analysis/access.py` | the algorithm: add a virtual source connected (0 m) to every service node; ONE Dijkstra gives nearest-service distance for every node; snap offsets added |
| `03_run_analysis.py` | Q6 sampling, population points, H3 cells, units, isochrones, writes tables + `results.json` |
| `sld/services_named.sld` | rule-based style: named / unnamed / outside area (+ labels below 1:8000) |
| `client/src/main.js` | MapLibre; `step` expression colours hexes by `dist_m` and the threshold changes with the speed toggle |
| `client/Dockerfile` | stage 1 node builds, stage 2 nginx serves `dist/` only |
| `k8s/*.yaml` | Secret (password), StatefulSet + PVC (database), Deployment + Service (client) |
| `.github/workflows/deploy.yml` | push → `npm ci` → build → upload artifact → deploy to Pages |

## Formulas to know cold
- distance = speed × time: 4.8 km/h × 15 min = 4.8×1000/60×15 = **1200 m**; 3.6 km/h → **900 m**; 30 min rural → 2400 m.
- Mercator area inflation = 1/cos²(lat); at 1.35° ≈ 1.0006.
- Network ratio = network distance ÷ straight-line distance (≥ 1).
- UTM zone = floor((lon+180)/6)+1 → floor(283.8/6)+1 = **48**; northern hemisphere EPSG = 32600 + zone = **32648**.

## Questions you will be asked (short answers)
1. *Why UTM, not 4326/3857?* Metres + low distortion locally; 4326 is degrees, 3857 inflates area/length with latitude.
2. *Why `representative_point` not centroid?* Centroid of a concave outline can fall outside it.
3. *What does `ST_DWithin` do that `ST_Distance<` doesn't?* Uses the index via bbox prefilter.
4. *Why a margin of 2 km?* A resident near the edge may walk to a service just outside; clipping would invent a gap.
5. *Why an undirected graph for walking?* Pedestrians ignore one-way rules; B2 mentions this as a cause of mismatch with routing engines.
6. *Why add snap offsets?* Points are not on the graph; the first/last metres are straight-line.
7. *What is MAUP?* Result changes with the size/shape of aggregation units. Show Q7 table.
8. *Why did the hex coverage differ from pixel coverage?* One distance per cell centre is applied to everybody in the cell.
9. *WMS 1.1.1 vs 1.3.0?* Axis order for EPSG:4326 (lon,lat vs lat,lon).
10. *Why MVT over WFS for buildings?* Tiles only fetch what is visible; WFS returns everything every time.
11. *PMTiles?* One file, tiles located via an index; browser fetches byte ranges (HTTP 206), no tile server.
12. *Why StatefulSet?* Stable identity + own PVC; database state must outlive the pod.
13. *What did `docker history` show?* Be ready to explain every layer of your image.
14. *Why did pg_tileserv show nothing at first?* Started before tables existed; restart reads table list.
15. *How would it scale to all Singapore?* Spatial index, H3 at res 8–9, tile caching, Dijkstra once per run not per point.

## "Change it live" drills (practise each until it takes < 2 minutes)
- Change threshold to 10 minutes → edit `walk.minutes`, rerun `03`, restart tileserv, reload client.
- Re-run Q2's three plans and explain the numbers.
- Add `shop=clinic`-style tag or remove `dentist` in `config.yaml` and say what changes downstream.
- Change a colour break in `hexColour()` in `main.js`.
- Run `kubectl delete pod postgis-0` and narrate the events.
- Reproduce one number from ANSWERS.md from a fresh psql prompt.
