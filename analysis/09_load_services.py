"""Load the OSM services (primary layer) and keep your earlier dataset for Q3.
Result in PostGIS:
  services          OSM-only healthcare (from 08_extract_osm_services.py)   <- analysis + Q1-Q5
  services_earlier  your earlier merged dataset (CHAS + OSM)                <- Q3 comparison / sensitivity
  study_area        the 3-area polygon
Run from the repo root:  python analysis/09_load_services.py
"""
import geopandas as gpd
from sqlalchemy import text
from common import engine, ROOT, RAW

eng = engine()
with eng.begin() as con:
    # keep the earlier dataset under a clear name (only once)
    has_old = con.execute(text("select to_regclass('public.healthcare_facilities') is not null")).scalar()
    has_new = con.execute(text("select to_regclass('public.services_earlier') is not null")).scalar()
    if has_old and not has_new:
        con.execute(text("ALTER TABLE healthcare_facilities RENAME TO services_earlier"))
        print("renamed healthcare_facilities -> services_earlier")

area = gpd.read_file(RAW / "area.gpkg").to_crs(4326).rename_geometry("geom")
area.to_postgis("study_area", eng, if_exists="replace", index=False)

svc = gpd.read_file(ROOT / "data" / "processed" / "services_osm.geojson").to_crs(4326)
svc["geometry"] = svc.geometry.force_2d()
svc = svc.rename_geometry("geom")
svc.to_postgis("services", eng, if_exists="replace", index=False)
print("loaded services:", len(svc), "| in area:", int(svc.in_area.sum()))

with eng.begin() as con:
    con.exec_driver_sql((ROOT / "sql" / "00_fix_tables.sql").read_text(encoding="utf-8"))
    con.exec_driver_sql((ROOT / "sql" / "01_prepare.sql").read_text(encoding="utf-8"))
print("prepared: PKs, UTM columns, indexes")
print("Next: docker compose restart pg_tileserv pg_featureserv")
