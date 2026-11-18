"""Phase 1b: load cleaned layers into PostGIS (EPSG:4326) and add the UTM copies + indexes."""
import geopandas as gpd
from sqlalchemy import text
from common import engine, RAW, ROOT

eng = engine()
with eng.begin() as con:
    con.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))

for table, f in (("study_area", "area.gpkg"), ("services", "services.gpkg"), ("buildings", "buildings.gpkg")):
    gdf = gpd.read_file(RAW / f).to_crs(4326).rename_geometry("geom")
    gdf.to_postgis(table, eng, if_exists="replace", index=False)
    print("loaded", table, len(gdf))

sql = (ROOT / "sql" / "01_prepare.sql").read_text()
with eng.begin() as con:
    con.exec_driver_sql(sql)
print("prepared: PKs, UTM columns, GiST indexes")
print("Now: docker compose restart pg_tileserv pg_featureserv   (they read the table list at start-up)")
