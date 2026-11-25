import geopandas as gpd

# Load healthcare facilities and study areas
healthcare = gpd.read_file("data/raw/healthcare_facilities.geojson")
areas = gpd.read_file("data/area.geojson")

areas = areas[
    areas["PLN_AREA_N"].isin(["TOA PAYOH", "BISHAN", "NOVENA"])
].to_crs(32648)

# Project healthcare points to metres
healthcare = healthcare.to_crs(32648)

# Assign planning area to facilities inside the study boundaries.
# Facilities outside the boundaries remain unassigned.
joined = gpd.sjoin(
    healthcare,
    areas[["PLN_AREA_N", "geometry"]],
    how="left",
    predicate="within"
)

healthcare["planning_area"] = joined["PLN_AREA_N"].values

# Keep the original attributes and add planning_area
healthcare = healthcare.to_crs(4326)

# Save final dataset
healthcare.to_file(
    "data/processed/healthcare_facilities.geojson",
    driver="GeoJSON"
)

print("Final healthcare dataset created")
print("Total:", len(healthcare))
print("\nPlanning area assignment:")
print(healthcare["planning_area"].value_counts(dropna=False))
print("\nFacility types:")
print(healthcare["subcategory"].value_counts())
