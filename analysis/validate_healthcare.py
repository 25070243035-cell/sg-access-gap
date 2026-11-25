import geopandas as gpd

gdf = gpd.read_file("data/raw/healthcare_facilities.geojson")

print("Total records:", len(gdf))
print("Missing names:", gdf["name"].isna().sum())
print("Missing source IDs:", gdf["source_id"].isna().sum())
print("Duplicate service IDs:", gdf["service_id"].duplicated().sum())
print("Missing geometries:", gdf.geometry.isna().sum())
print("Empty geometries:", gdf.geometry.is_empty.sum())
print("Invalid geometries:", (~gdf.geometry.is_valid).sum())
print("Non-point geometries:", (gdf.geom_type != "Point").sum())
print("CRS:", gdf.crs)
