"""Phase 1a: area polygon + OSM services, buildings and walking network (area + 2 km margin)."""
import geopandas as gpd, pandas as pd, osmnx as ox
from shapely.geometry import Point
from shapely.ops import unary_union
from common import cfg, ROOT, RAW

c = cfg()
EPSG = c["utm_epsg"]
ox.settings.use_cache = True
ox.settings.log_console = False

# ---------- 1. study area ----------
a = c["area"]
bf = ROOT / a["boundary_file"]
if bf.exists():
    g = gpd.read_file(bf).to_crs(4326)
    if a.get("boundary_values"):
        field = a["boundary_field"]
        if field not in g.columns:
            raise SystemExit(f"Field {field} not in {list(g.columns)} - fix boundary_field in config.yaml")
        want = {v.upper() for v in a["boundary_values"]}
        g = g[g[field].astype(str).str.upper().isin(want)]
        if g.empty:
            raise SystemExit("No polygons matched boundary_values")
else:
    print("boundary_file not found -> using Nominatim:", a["nominatim_queries"])
    g = ox.geocode_to_gdf(a["nominatim_queries"]).to_crs(4326)
area = unary_union(list(g.geometry.make_valid()))
area_gdf = gpd.GeoDataFrame({"name": [a["name"]]}, geometry=[area], crs=4326)
area_gdf.to_file(RAW / "area.gpkg", driver="GPKG")

area_utm = gpd.GeoSeries([area], crs=4326).to_crs(EPSG).iloc[0]
margin_poly = gpd.GeoSeries([area_utm.buffer(c["margin_m"])], crs=EPSG).to_crs(4326).iloc[0]
b500_poly = gpd.GeoSeries([area_utm.buffer(500)], crs=EPSG).to_crs(4326).iloc[0]

# ---------- 2. services ----------
print("Downloading services ...")
def norm(df):
    """osmnx 2.x index = (element, id); osmnx 1.x = (element_type, osmid). Make both the same."""
    return df.reset_index().rename(columns={"element_type": "element", "id": "osmid"})

raw = norm(ox.features_from_polygon(margin_poly, c["service"]["tags"]))
for col in ("name", "amenity", "healthcare"):
    if col not in raw.columns:
        raw[col] = None
raw["osm_id"] = raw["element"].astype(str) + "/" + raw["osmid"].astype(str)   # e.g. node/123 (valid OSM URL path)
raw["source_geom"] = raw.geometry.geom_type
# polygons -> representative point (always inside the polygon, unlike the centroid)
raw["geometry"] = raw.geometry.apply(lambda g: g if g.geom_type == "Point" else g.representative_point())
raw["type"] = raw["amenity"].fillna(raw["healthcare"]).fillna("other")
n0 = len(raw)
raw = raw.drop_duplicates(subset="osm_id")
raw["_k"] = raw["name"].fillna("").str.lower() + raw.geometry.x.round(6).astype(str) + raw.geometry.y.round(6).astype(str)
raw = raw.drop_duplicates(subset="_k")
svc = gpd.GeoDataFrame(raw[["osm_id", "element", "name", "type", "source_geom", "geometry"]], crs=4326)
svc["in_area"] = svc.geometry.within(area)
print(f"services: {n0} raw -> {len(svc)} after de-dup; inside area: {int(svc.in_area.sum())}")
if svc.in_area.sum() < 15:
    print("WARNING: fewer than 15 features in the area - widen the area or the tags (assignment rule).")
svc.to_file(RAW / "services.gpkg", driver="GPKG")

# ---------- 3. buildings (area + 500 m: Q2 counts buildings within 500 m of a service) ----------
print("Downloading buildings ...")
b = norm(ox.features_from_polygon(b500_poly, {"building": True}))
b = b[b.geometry.geom_type.isin(["Polygon", "MultiPolygon"])].copy()
b["osm_id"] = b["element"].astype(str) + "/" + b["osmid"].astype(str)
for col in ("name", "building:levels"):
    if col not in b.columns:
        b[col] = None
b["levels"] = pd.to_numeric(b["building:levels"], errors="coerce")
b["building"] = b["building"].astype(str)
b = gpd.GeoDataFrame(b[["osm_id", "building", "name", "levels", "geometry"]], crs=4326).drop_duplicates("osm_id")
print("buildings:", len(b))
b.to_file(RAW / "buildings.gpkg", driver="GPKG")

# ---------- 4. walking network ----------
print("Downloading walking network (can take a few minutes) ...")
G = ox.graph_from_polygon(margin_poly, network_type="walk", simplify=True)
ox.save_graphml(G, RAW / "walk.graphml")
print("walk graph:", len(G.nodes), "nodes,", len(G.edges), "edges")
