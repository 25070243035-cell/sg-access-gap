
import geopandas as gpd
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv
import shapely

load_dotenv()

# Read database settings
user = os.getenv("POSTGRES_USER", "postgres")
password = os.getenv("POSTGRES_PASSWORD")
database = os.getenv("POSTGRES_DB", "sgaccess")

if not password:
    raise ValueError("POSTGRES_PASSWORD not found in .env")

# Connect to PostgreSQL
engine = create_engine(
    f"postgresql+psycopg2://{user}:{password}@localhost:5433/{database}"
)

# Load healthcare facilities
gdf = gpd.read_file(
    "data/processed/healthcare_facilities.geojson"
)

print("Original CRS:", gdf.crs)
print("Original records:", len(gdf))

# Convert all geometries to 2D (remove Z dimension)
gdf["geometry"] = gdf.geometry.apply(
    lambda geom: shapely.force_2d(geom) if geom is not None else None
)

# Ensure correct CRS
if gdf.crs is None:
    raise ValueError("Input GeoJSON has no CRS defined")

gdf = gdf.to_crs(epsg=4326)

print("Geometry types:")
print(gdf.geometry.geom_type.value_counts())

print("Has Z dimension:", gdf.geometry.has_z.any())

# Import into PostGIS
gdf.to_postgis(
    name="healthcare_facilities",
    con=engine,
    schema="public",
    if_exists="replace",
    index=False
)

print("\nHealthcare facilities imported successfully!")
print("Records imported:", len(gdf))

engine.dispose()
