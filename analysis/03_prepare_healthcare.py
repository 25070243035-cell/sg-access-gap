
from pathlib import Path
import geopandas as gpd
import pandas as pd

RAW = Path("data/raw/healthcare")
OUT = Path("data/raw/services.gpkg")

files = {
    "hospital": RAW / "hospitals.geojson",
    "pharmacy": RAW / "pharmacies.geojson",
    "clinic": RAW / "clinics.geojson",
}

frames = []

for service_type, path in files.items():

    print("\nReading:", path.name)

    gdf = gpd.read_file(path)

    # Normalize geometry
    gdf = gdf.to_crs(4326)
    gdf["geometry"] = gdf.geometry.force_2d()

    # Normalize identifying fields
    for col in [
        "name",
        "address",
        "postcode",
        "phone",
        "website",
        "opening_hours",
        "source",
        "source_id",
        "osm_id",
    ]:
        if col not in gdf.columns:
            gdf[col] = None

    # Standardize service attributes
    gdf["service_type"] = service_type
    gdf["category"] = "Healthcare"

    # Preserve existing source identifiers
    gdf["original_id"] = (
        gdf["source_id"]
        .fillna(gdf["osm_id"])
        .fillna(gdf.get("id", pd.Series(index=gdf.index, dtype="object")))
        .astype(str)
    )

    gdf = gdf[
        [
            "name",
            "category",
            "service_type",
            "address",
            "postcode",
            "phone",
            "website",
            "opening_hours",
            "source",
            "original_id",
            "geometry",
        ]
    ].copy()

    frames.append(gdf)

    print("Records:", len(gdf))

# Combine datasets without removing shared coordinates
services = gpd.GeoDataFrame(
    pd.concat(frames, ignore_index=True),
    geometry="geometry",
    crs=4326,
)

# Remove only records with missing or empty geometry
services = services[
    services.geometry.notna()
    & ~services.geometry.is_empty
].copy()

# Assign unique internal identifiers
services.insert(
    0,
    "service_id",
    [f"HC-{i:06d}" for i in range(1, len(services) + 1)]
)

# Save
OUT.parent.mkdir(parents=True, exist_ok=True)

if OUT.exists():
    OUT.unlink()

services.to_file(
    OUT,
    driver="GPKG",
    layer="services"
)

print("\n========== INTEGRATION COMPLETE ==========")
print("Total healthcare records:", len(services))
print("\nBreakdown:")
print(services["service_type"].value_counts())
print("\nCRS:", services.crs)
print("Geometry:", services.geometry.geom_type.value_counts().to_dict())
print("Output:", OUT)
print("==========================================")
