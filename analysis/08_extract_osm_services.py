"""Phase 1 (offline version): healthcare services from the regional OSM PBF you already downloaded.
Replaces the failing Overpass download. Writes:
  data/processed/services_osm.geojson   (what the analysis reads)
  data/raw/services_osm.gpkg
Run from the repo root:  python analysis/08_extract_osm_services.py
"""
import sys
from pathlib import Path
import osmium
import geopandas as gpd
import pandas as pd
from shapely import from_wkb
from shapely.geometry import Point, box

PBF = sys.argv[1] if len(sys.argv) > 1 else "data/raw/malaysia-singapore-brunei-261118.osm.pbf"
EPSG = 32648
MARGIN = 2000
AMENITY = {"hospital", "clinic", "doctors", "pharmacy", "dentist"}   # must match config.yaml

area = gpd.read_file("data/raw/area.gpkg").to_crs(4326)
area_geom = area.geometry.union_all()
margin = gpd.GeoSeries([area.to_crs(EPSG).geometry.union_all().buffer(MARGIN)], crs=EPSG).to_crs(4326).iloc[0]
clip_box = box(*margin.bounds)


def wanted(tags):
    return tags.get("amenity") in AMENITY or "healthcare" in tags


class H(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.wkb = osmium.geom.WKBFactory()

    def _add(self, tags, osm_id, element, geom, src):
        if geom is None or geom.is_empty or not geom.intersects(clip_box):
            return
        pt = geom if geom.geom_type == "Point" else geom.representative_point()   # inside the polygon, unlike centroid
        self.rows.append({
            "osm_id": osm_id, "element": element,
            "name": tags.get("name"),
            "amenity": tags.get("amenity"), "healthcare": tags.get("healthcare"),
            "operator": tags.get("operator"), "opening_hours": tags.get("opening_hours"),
            "postcode": tags.get("addr:postcode"),
            "source_geom": src, "geometry": pt})

    def node(self, n):
        if wanted(n.tags) and n.location.valid():
            self._add(n.tags, f"node/{n.id}", "node", Point(n.location.lon, n.location.lat), "point")

    def area(self, a):                       # closed ways AND multipolygon relations
        if wanted(a.tags):
            try:
                g = from_wkb(self.wkb.create_multipolygon(a))
            except Exception:
                return
            el = "way" if a.from_way() else "relation"
            self._add(a.tags, f"{el}/{a.orig_id()}", el, g, "polygon")


print("Scanning PBF (a few minutes) ...")
h = H()
h.apply_file(PBF, locations=True, idx="sparse_file_array")

df = pd.DataFrame(h.rows)
if df.empty:
    raise SystemExit("No healthcare features found - check the PBF path.")
n_raw = len(df)
g = gpd.GeoDataFrame(df, geometry="geometry", crs=4326)
g["type"] = g["amenity"].fillna(g["healthcare"]).fillna("other")
g = g.drop_duplicates("osm_id")                                   # same OSM object twice
k = g["name"].fillna("").str.lower() + g.geometry.x.round(6).astype(str) + g.geometry.y.round(6).astype(str)
g = g[~k.duplicated()].copy()                                     # same name at the same coordinates
g["in_area"] = g.geometry.within(area_geom)
g.insert(0, "service_id", [f"osm_{i}" for i in range(len(g))])

Path("data/processed").mkdir(parents=True, exist_ok=True)
g.to_file("data/processed/services_osm.geojson", driver="GeoJSON")
g.to_file("data/raw/services_osm.gpkg", driver="GPKG")

print(f"\nraw features: {n_raw}   after de-duplication (osm_id, name+coords): {len(g)}")
print("inside study area:", int(g.in_area.sum()), "  inside area + 2 km margin:", len(g))
print("by type (inside area):\n", g[g.in_area]["type"].value_counts().to_string())
print("no name tag (inside area): %.1f%%" % (100 * g[g.in_area]["name"].isna().mean()))
if g.in_area.sum() < 15:
    print("WARNING: fewer than 15 OSM features in the area (assignment rule). Widen tags/area.")
