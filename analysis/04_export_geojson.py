"""Phase 5a: export tables to GeoJSON (tippecanoe input)."""
import geopandas as gpd
from common import engine, EXPORT

eng = engine()
jobs = {"hex_res8": "SELECT h3, pop, dist_m, straight_m, covered_48, covered_36, pop_beyond_48, pop_beyond_36, geom FROM hex_res8",
        "hex_res9": "SELECT h3, pop, dist_m, straight_m, covered_48, covered_36, pop_beyond_48, pop_beyond_36, geom FROM hex_res9",
        "services": "SELECT osm_id, name, type, in_area, geom FROM services",
        "isochrone": "SELECT kind, area_km2, geom FROM isochrone_union",
        "buffer": "SELECT 'straight_buffer' AS kind, area_km2, geom FROM buffer_union",
        "buildings": "SELECT osm_id, building, area_m2, geom FROM buildings"}
for name, q in jobs.items():
    g = gpd.read_postgis(q, eng, geom_col="geom")
    g.to_file(EXPORT / f"{name}.geojson", driver="GeoJSON", COORDINATE_PRECISION=6)
    print("exported", name, len(g))

