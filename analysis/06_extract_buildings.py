
import osmium
import geopandas as gpd

from pathlib import Path
from shapely.geometry import Polygon, box

PBF = "data/raw/malaysia-singapore-brunei-261118.osm.pbf"
OUTPUT = "data/raw/buildings.gpkg"

# Recreate the 2 km study-area buffer
area = gpd.read_file("data/raw/area.gpkg").to_crs("EPSG:32648")
margin = area.geometry.union_all().buffer(2000)

bounds = gpd.GeoSeries(
    [margin], crs="EPSG:32648"
).to_crs("EPSG:4326").total_bounds

clip_box = box(*bounds)

class BuildingExtractor(osmium.SimpleHandler):

    def __init__(self):
        super().__init__()
        self.records = []
        self.total = 0
        self.errors = 0

    def way(self, w):

        if not w.tags.get("building"):
            return

        self.total += 1

        try:
            coords = []

            for n in w.nodes:
                if not n.location.valid():
                    return
                coords.append((n.location.lon, n.location.lat))

            if len(coords) < 4 or coords[0] != coords[-1]:
                return

            polygon = Polygon(coords)

            if polygon.is_empty or not polygon.is_valid:
                return

            if not polygon.intersects(clip_box):
                return

            self.records.append({
                "osm_id": int(w.id),
                "building": w.tags.get("building"),
                "geometry": polygon
            })

        except Exception:
            self.errors += 1

print("Extracting building footprints from PBF...")
handler = BuildingExtractor()

handler.apply_file(
    PBF,
    locations=True,
    idx="sparse_file_array"
)

print("\nExtraction complete.")
print("Building ways scanned:", handler.total)
print("Valid footprints extracted:", len(handler.records))
print("Errors:", handler.errors)

if not handler.records:
    raise RuntimeError("No buildings extracted. Do not continue.")

buildings = gpd.GeoDataFrame(
    handler.records,
    geometry="geometry",
    crs="EPSG:4326"
)

buildings.to_file(OUTPUT, driver="GPKG")

print("\nSaved:", OUTPUT)
print("Total buildings:", len(buildings))
