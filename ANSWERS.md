# ANSWERS.md

**Area:** Toa Payoh + Bishan + Novena, Singapore  **Area type:** urban (city)
**Service type:** healthcare (amenity = hospital | clinic | doctors | pharmacy | dentist, healthcare = *)
**OSM feature count (de-duplicated, inside area):** ___   **Earlier repo:** ___
**UTM zone:** 48N, EPSG:32648 (lon ≈ 103.8°E; zone 48 spans 102–108°E)
**Walking threshold:** 15 min × 4.8 km/h = **1.2 km** (urban). Elderly case: 3.6 km/h → 900 m.

> Rule: every answer = exact URL/SQL + raw output + screenshot where asked + 2–4 sentences in YOUR words.
> Screenshots go in `docs/screenshots/` and are linked with relative paths: `![](docs/screenshots/q4_v111.png)`.

---
## Q1 One area, four areas
**Run:** `docker compose exec db psql -U <user> -d <db> -f /sql/02_q1_area_four_ways.sql`
**Paste:** the output row (units: deg², m², m², m²) and `ratio_3857_over_utm` vs `expected_1_over_cos2_lat`.
**Explain (hit these):** degrees² is not an area unit; `geography` measures on the ellipsoid (reference); Web Mercator scale is 1/cos φ per axis so area inflates by 1/cos²φ; at φ≈1.35° that is ≈1.0006, so Singapore is almost undistorted. A small residual (~0.04 %) comes from UTM's own scale factor 0.9996 (and sphere-vs-ellipsoid), so the match is close but not exact. Earlier project: distances came from PostGIS `geography` (metres on the spheroid) – check your old SQL/`app.py` and quote the line.

## Q2 Indexes and query plans
**Run:** `docker compose exec db psql -U <user> -d <db> -f /sql/03_q2_index.sql` (three EXPLAIN ANALYZE blocks)
**Paste:** Execution Time and the scan node for A (no index: `Seq Scan on buildings`), B (`Index Scan`/`Bitmap Index Scan using buildings_geom_utm_gix`), C (ST_Distance < 500: back to Seq Scan / nested loop).
| Plan | Scan node on buildings | Execution time |
|---|---|---|
| A no index |  |  |
| B GiST + ST_DWithin |  |  |
| C GiST + ST_Distance < 500 |  |  |
**Explain:** GiST stores bounding boxes in an R-tree; ST_DWithin expands to `geom && expanded-bbox` so the index prefilters, then exact distance runs only on candidates. `ST_Distance(a,b) < 500` hides the bbox test from the planner, so every pair is computed.

## Q3 Data quality vs earlier source
**Run:** `sql/04_q3_quality.sql`; run the commented old-DB query in your earlier database.
**Paste:** % unnamed, pairs ≤ 25 m, count here vs earlier project (state its source: OneMap/data.gov.sg/OSM?).
| Verified service (name, OSM id) | Second source used | Correct / misplaced / closed |
|---|---|---|
**Explain:** why counts differ (different source, tags counted, duplicates as node + building outline, closed facilities).

## Q4 The axis-order trap
**Capabilities:** `http://localhost:8080/geoserver/sg/wms?service=WMS&version=1.3.0&request=GetCapabilities` → paste `<BoundingBox CRS="EPSG:4326" minx=… miny=… maxx=… maxy=…>` of `sg:services` (note which is lat, which is lon).
**GetMap 1.1.1:** `…/sg/wms?service=WMS&version=1.1.1&request=GetMap&layers=sg:services&styles=&format=image/png&width=768&height=512&srs=EPSG:4326&bbox=<lon_min>,<lat_min>,<lon_max>,<lat_max>`
**GetMap 1.3.0 (same four numbers):** `…&version=1.3.0&request=GetMap&…&crs=EPSG:4326&bbox=<same four numbers>`
**Screenshots:** both images (one is correct, the other blank or elsewhere). **Explain:** WMS 1.1.1 always uses lon,lat; WMS 1.3.0 follows the EPSG registry axis order for EPSG:4326, which is lat,lon, so the same numbers describe a different (often invalid) box. Cite the 1.3.0 spec section on axis order.

## Q5 WFS with a filter, two formats
**GML 3.2:** `http://localhost:8080/geoserver/sg/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=sg:services&cql_filter=name%20IS%20NOT%20NULL%20AND%20in_area%3Dtrue&srsName=EPSG:4326&outputFormat=gml32`
**GeoJSON:** same with `&outputFormat=application/json`
**Paste:** `numberMatched` (check against `sql/05_wfs_and_api_checks.sql`), file sizes (KB), first coordinate pair in each. Expected: GML 3.2 with EPSG:4326 → **lat lon**; GeoJSON → **lon lat** (RFC 7946). **Explain** why, and why GeoJSON is smaller.

## Q6 Straight line vs street network
**Run:** `python analysis/03_run_analysis.py` → `analysis/output/results.json` (`q6`), `analysis/output/q6_samples.csv`, PostGIS `q6_worst`.
**Paste:** different nearest in __ / 30; median ratio __; max ratio __ (seed 42, points ≥150 m from a street rejected).
**Screenshot:** `q6_worst` in QGIS or the client (point, straight line, network route). **Name the barrier** (look at the route: expressway, canal, MRT viaduct, reservoir, gated estate). **Compare:** earlier project ranked by `<->`/ST_Distance on geography = straight line.

## Q7 Coverage and the MAUP
**Paste** from `results.json`: `q7_pixel` (100 m pixel truth: network vs buffer), `q7_units` (subzone centre), `q7_h3.8`, `q7_h3.9` (cell-centre method) and each `worst_cell_h3`.
| Unit | % population beyond 1.2 km |
|---|---|
| Straight-line buffer (pixels) | |
| Network (pixels, reference) | |
| Subzones (centre) | |
| H3 res 8 | |
| H3 res 9 | |
**Explain:** same data, different zoning → different answer = MAUP (scale + zoning effect). Say whether the *conclusion* (who is left out, order of magnitude) changes.

## Q8 Who is the model for?
`results.json → q8` (4.8 vs 3.6 km/h = 1200 m vs 900 m), `top5_cells_lost_when_slow` per H3 resolution, `hex_res9.pop_lost_elderly`. **Screenshot:** client with "Older adults" selected. **Explain** where coverage is lost (typically blocks that only just reach a clinic).

## Q9 Three ways to ship the same map
DevTools → Network, *Disable cache*, clear, then in the client choose the buildings mode at zoom 12 / 14 / 16 (`#map=` in the URL helps). Record requests, KB transferred, Finish time.
| Zoom | (a) WMS PNG tiles req / KB / s | (b) WFS GeoJSON req / KB / s | (c) MVT pg_tileserv req / KB / s |
|---|---|---|---|
| 12 | | | |
| 14 | | | |
| 16 | | | |
**Explain:** WFS cost is independent of zoom (whole dataset every time) and breaks first as the area grows; raster tiles cost grows with the visible tile count but not with feature count; MVT sends only visible tiles and stays client-styleable. **Earlier project:** Flask JSON for a radius (small) + one WMS layer; at city scale a single GeoJSON of all 16,487 features would hit the same wall as (b).

## Q10 Image size
`docker build -f client/Dockerfile.single -t sg-client:single client` · `docker build -t sg-client:multi client` · `docker images sg-client` · `docker history sg-client:multi`.
**Explain:** single stage keeps Node, npm cache, `node_modules` and source; multi-stage copies only `dist/` into nginx-alpine. Name the largest layer of the small image (usually the nginx base, then the JS bundle).

## Q11 Self-healing and state
`kubectl apply -f k8s/` → load data (`scripts/k8s_up.sh`) → `kubectl get pods -w` in one terminal, `kubectl delete pod postgis-0` in another; paste timestamps → seconds to Running. Verify with `kubectl exec postgis-0 -- psql -U gis -d sgaccess -c "select count(*) from services"`.
Repeat with `k8s-variants/postgis-emptydir.yaml` (delete StatefulSet + PVC first): count is gone/tables missing.
**Explain:** StatefulSet = stable identity (postgis-0), stable DNS, its own PVC re-attached to the same pod; Deployment pods are interchangeable and would share or lose storage.

## Q12 Static vs server deployment
Open the public URL, DevTools Network, zoom 14, filter `pmtiles`: paste one request's `Range: bytes=…` header and `206 Partial Content`; total KB for the view. Compare with Q9(c).
**Explain:** server stack can (1) run live SQL/spatial filters, CQL, WFS/WCS and change data without rebuilding; (2) serve rasters/WMS reprojection and authenticated/writeable data. Static: zero servers, free, CDN-cached, scales to any traffic.
