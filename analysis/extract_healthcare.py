import geopandas as gpd

# Load the copied master dataset
services = gpd.read_file("data/raw/singapore_services.geojson")

# Load the three study-area boundaries
areas = gpd.read_file("data/area.geojson")
areas = areas[
    areas["PLN_AREA_N"].isin(["TOA PAYOH", "BISHAN", "NOVENA"])
].to_crs(32648)

# Create the 2 km buffer
study_boundary = areas.geometry.union_all()
buffered_boundary = study_boundary.buffer(2000)

# Select healthcare facilities within the buffer
healthcare = services[
    services["category"] == "Healthcare"
].to_crs(32648)

healthcare = healthcare[
    healthcare.geometry.within(buffered_boundary)
].copy()

# Save in the original geographic CRS
healthcare = healthcare.to_crs("EPSG:4326")
healthcare.to_file(
    "data/raw/healthcare_facilities.geojson",
    driver="GeoJSON"
)

print("Healthcare dataset created successfully")
print("Total facilities:", len(healthcare))
print("\nFacility types:")
print(healthcare["subcategory"].value_counts())
print("\nCRS:", healthcare.crs)
