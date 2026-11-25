import geopandas as gpd

for path in ["data/raw/area.gpkg", "data/raw/services.gpkg"]:
    print("\n---", path, "---")
    gdf = gpd.read_file(path)
    print("Records:", len(gdf))
    print("CRS:", gdf.crs)
    print("Geometry:", gdf.geom_type.value_counts().to_dict())
    print("Columns:", list(gdf.columns))
