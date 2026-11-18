# 3-day completion plan (deadline assumed Thu 19 Nov; today Tue 17 Nov)

Rule: **commit after every block** (history counts). Order = marks per hour. If time runs out cut from the bottom.

## Day 1 – Tue 17 Nov  (≈10 h)  stack + data + Q1–Q5
| h | Block | Output |
|---|---|---|
| 0.5 | Register area+service in class sheet (check Overpass count ≥ 15 first, copy old repo link) | row in sheet |
| 1 | Create repo, copy this scaffold, `.env`, `docker compose up -d` | **setup screenshot** (4 healthy + GeoServer admin) |
| 1 | Put boundary polygons in `data/`, run `01_download_osm.py`, `00_get_rasters.py` | gpkg + graphml |
| 1.5 | `02_load_postgis.py`, Q1, Q2, Q3 (+verify 5 services) | ANSWERS Q1–Q3 |
| 2 | GeoServer: create workspace/store/layer **by hand once**, then `geoserver_setup.sh`; DEM; SLD | Q4, Q5 + screenshots |
| 2 | Study notes S1 + S2 (write in own words, one diagram each) | `study/S1`, `S2` |
| 1 | Two Killercoda Kubernetes scenarios, screenshot | `study/labs/` |
## Day 2 – Wed 18 Nov  (≈11 h)  analysis + client + Docker
| 2.5 | `03_run_analysis.py` (debug as needed) | tables + `results.json` |
| 2 | Q6, Q7, Q8 write-up + screenshots (worst case map) | ANSWERS Q6–Q8 |
| 1 | Restart tileserv/featureserv, open client in server mode, fix layers | working client |
| 1.5 | Q9 measurements (9 runs) | table |
| 1 | `04_export_geojson.py`, `make_pmtiles.sh`, push, enable Pages (Actions) | live URL |
| 0.5 | Q10 (two docker builds, `docker history`) | Q10 |
| 1.5 | Study notes S3 + S4 | `study/S3`, `S4` |
## Day 3 – Thu 19 Nov  (≈8 h)  Kubernetes + finish + viva prep
| 2 | `k8s_up.sh`, Q11 (both experiments with timestamps) | Q11 |
| 0.5 | Q12 on the public URL (private window + phone) | Q12 |
| 1 | README: URL, sources, debugging log; `.gitignore` check; no secrets; files < 100 MB | clean repo |
| 1 | Walk the **submission checklist** in the PDF line by line | all ticked |
| 3 | **Viva prep** with `VIVA_GUIDE.md`: re-run each Q's command from memory, do the "change it live" drills | confident |
Skip bonus unless everything above is done.

## Cut list if you are behind (lowest marks per hour first)
3-D columns & polish → MAUP extras → separate subzone file (use the area polygons) → buildings proxy instead of WorldPop.
**Never cut:** evidence for each Q, setup screenshot, public URL, green Action, kind cluster working.
