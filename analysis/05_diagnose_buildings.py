
import osmium
import geopandas as gpd
from shapely.geometry import box
from shapely import from_wkb

PBF = "data/raw/malaysia-singapore-brunei-261118.osm.pbf"

area = gpd.read_file("data/raw/area.gpkg").to_crs("EPSG:32648")
margin = area.geometry.union_all().buffer(2000)
bounds = gpd.GeoSeries([margin], crs="EPSG:32648").to_crs(4326).total_bounds
clip_box = box(*bounds)

class BuildingCheck(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.factory = osmium.geom.WKBFactory()
        self.total = 0
        self.closed = 0
        self.valid = 0
        self.errors = 0
        self.samples = 0

    def way(self, w):
        if not w.tags.get("building"):
            return

        self.total += 1

        if len(w.nodes) < 4 or w.nodes[0].ref != w.nodes[-1].ref:
            return

        self.closed += 1

        try:
            geom = from_wkb(self.factory.create_polygon(w))

            if geom.is_valid and not geom.is_empty:
                if geom.intersects(clip_box):
                    self.valid += 1

        except Exception as e:
            self.errors += 1
            if self.samples < 5:
                print("Geometry error:", str(e))
                self.samples += 1

print("Scanning PBF for building ways...")
handler = BuildingCheck()
handler.apply_file(PBF, locations=True, idx="sparse_file_array")

print("\nBUILDING DIAGNOSTICS")
print("Building ways:", handler.total)
print("Closed ways:", handler.closed)
print("Valid geometries in study buffer:", handler.valid)
print("Geometry errors:", handler.errors)
