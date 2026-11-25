
import osmium
import geopandas as gpd
import networkx as nx
import osmnx as ox

from pathlib import Path
from shapely.geometry import LineString, box
from shapely import from_wkb
from math import radians, sin, cos, sqrt, atan2

PBF = "data/raw/malaysia-singapore-brunei-261118.osm.pbf"
OUT = Path("data/raw")

# Study area + 2 km margin
area = gpd.read_file("data/raw/area.gpkg").to_crs("EPSG:32648")
margin = area.geometry.union_all().buffer(2000)

bounds = gpd.GeoSeries(
    [margin], crs="EPSG:32648"
).to_crs("EPSG:4326").total_bounds

west, south, east, north = bounds
clip_box = box(west, south, east, north)

WALKABLE = {
    "footway", "path", "pedestrian", "steps",
    "track", "residential", "living_street",
    "service", "unclassified", "tertiary",
    "secondary", "primary", "trunk",
    "cycleway", "road"
}

def distance_m(a, b):
    lon1, lat1 = map(radians, a)
    lon2, lat2 = map(radians, b)
    dlon, dlat = lon2-lon1, lat2-lat1
    h = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    return 6371000 * 2 * atan2(sqrt(h), sqrt(1-h))

class Extractor(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.G = nx.MultiDiGraph()
        self.G.graph["crs"] = "EPSG:4326"
        self.buildings = []
        self.wkb = osmium.geom.WKBFactory()

    def way(self, w):
        highway = w.tags.get("highway")

        if (
            highway in WALKABLE
            and w.tags.get("foot") != "no"
            and w.tags.get("access") not in {"no", "private"}
        ):
            nodes = []

            for n in w.nodes:
                if n.location.valid():
                    nodes.append((int(n.ref), n.location.lon, n.location.lat))

            for a, b in zip(nodes[:-1], nodes[1:]):
                u, lon1, lat1 = a
                v, lon2, lat2 = b

                line = LineString([(lon1, lat1), (lon2, lat2)])
                if not line.intersects(clip_box):
                    continue

                self.G.add_node(u, x=lon1, y=lat1)
                self.G.add_node(v, x=lon2, y=lat2)

                length = distance_m((lon1, lat1), (lon2, lat2))
                attrs = {
                    "osmid": int(w.id),
                    "length": float(length),
                    "highway": highway
                }

                self.G.add_edge(u, v, **attrs)
                self.G.add_edge(v, u, **attrs)

        if w.tags.get("building"):
            try:
                geom = from_wkb(self.wkb.create_polygon(w))
                if not geom.is_empty and geom.is_valid and geom.intersects(clip_box):
                    self.buildings.append({
                        "osm_id": int(w.id),
                        "building": w.tags.get("building"),
                        "geometry": geom
                    })
            except Exception:
                pass

print("Reading regional PBF. This may take several minutes...")

handler = Extractor()
handler.apply_file(PBF, locations=True, idx="sparse_file_array")

print("OSM scan complete.")

# Save walking graph
if handler.G.number_of_edges() == 0:
    raise RuntimeError("No walking edges extracted. Check the PBF and boundary.")

graph_path = OUT / "walk.graphml"
ox.io.save_graphml(handler.G, filepath=graph_path)

# Save building footprints
if handler.buildings:
    buildings = gpd.GeoDataFrame(
        handler.buildings, geometry="geometry", crs="EPSG:4326"
    )
    buildings.to_file(OUT / "buildings.gpkg", driver="GPKG")
else:
    print("WARNING: No building footprints extracted.")

print("\nEXTRACTION SUMMARY")
print("Walking nodes:", handler.G.number_of_nodes())
print("Walking edges:", handler.G.number_of_edges())
print("Buildings:", len(handler.buildings))
print("Graph:", graph_path)
print("Buildings file:", OUT / "buildings.gpkg")
