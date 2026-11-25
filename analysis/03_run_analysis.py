"""Phase 3: walking network vs straight line, H3 coverage, MAUP, elderly walkers.
Produces PostGIS tables (hex_res8, hex_res9, units_access, isochrone_*, buffer_union, q6_*, pop_points)
and analysis/output/results.json (numbers for ANSWERS.md Q6-Q8)."""
import json
import numpy as np, pandas as pd, geopandas as gpd, osmnx as ox, h3, shapely, rasterio, rasterio.mask
from pyproj import Transformer
from rasterio.transform import xy as raster_xy
from shapely.geometry import Point, LineString, Polygon, mapping
from common import cfg, engine, threshold_m, RAW, OUT, ROOT
from access import Network, service_isochrone_union, straight_nearest

c = cfg(); EPSG = c["utm_epsg"]
W = c["walk"]
THR = threshold_m(W["speed_kmh"], W["minutes"])            # 1200 m urban
THR_SLOW = threshold_m(W["slow_speed_kmh"], W["minutes"])  # 900 m
to_utm = Transformer.from_crs(4326, EPSG, always_xy=True)
to_ll = Transformer.from_crs(EPSG, 4326, always_xy=True)
eng = engine()
res = {"threshold_m": THR, "threshold_slow_m": THR_SLOW, "minutes": W["minutes"],
       "speed_kmh": W["speed_kmh"], "slow_speed_kmh": W["slow_speed_kmh"]}

def write(gdf_utm_or_ll, name, crs):
    g = gdf_utm_or_ll.set_crs(crs, allow_override=True).to_crs(4326).rename_geometry("geom")
    g.to_postgis(name, eng, if_exists="replace", index=False)
    print("wrote", name, len(g))

# ---------- load ----------
area = gpd.read_file(RAW / "area.gpkg").to_crs(4326).geometry.iloc[0]
area_utm = gpd.GeoSeries([area], crs=4326).to_crs(EPSG).iloc[0]




svc = gpd.read_file(
    ROOT / "data/processed/services_osm.geojson"
).to_crs(EPSG)

# Use the actual healthcare facility identifiers
svc_ids = svc["service_id"].astype(str).tolist()

# Facility coordinates in the projected CRS
svc_xy = np.c_[svc.geometry.x, svc.geometry.y]

# Identify facilities inside the exact study boundary
svc["in_area"] = svc.geometry.within(area_utm)

print(
    "Healthcare facilities:", len(svc),
    "| Inside study area:", int(svc["in_area"].sum()),
    "| Outside but within buffer:", int((~svc["in_area"]).sum())
)



G = ox.project_graph(ox.load_graphml(RAW / "walk.graphml"), to_crs=f"EPSG:{EPSG}")
G = ox.truncate.largest_component(G, strongly=False)
net = Network.from_osmnx(G)
edges = ox.graph_to_gdfs(G, nodes=False).reset_index()
print("network:", net.U.number_of_nodes(), "nodes")

# ---------- Q6: 30 random points, straight vs network ----------
rng = np.random.default_rng(c["random_seed"])
minx, miny, maxx, maxy = area_utm.bounds
pts = []
while len(pts) < 30:
    p = (rng.uniform(minx, maxx), rng.uniform(miny, maxy))
    if area_utm.contains(Point(p)) and net.snap([p])[1][0] <= 150:   # reject water/forest >150 m from a street
        pts.append(p)
pts = np.array(pts)
q6, pred = net.nearest_service(svc_ids, svc_xy, pts)
q6["straight_m"], q6["straight_svc"] = straight_nearest(svc_ids, svc_xy, pts)
q6["different"] = q6["svc_id"] != q6["straight_svc"]
q6["ratio"] = q6["net_dist_m"] / q6["straight_m"]
res["q6"] = {"n": 30, "different_nearest": int(q6.different.sum()),
             "median_ratio": float(q6.ratio.median()), "max_ratio": float(q6.ratio.max()),
             "mean_ratio": float(q6.ratio.mean())}
w = int(q6.ratio.idxmax())
route = [tuple(pts[w])] + net.route_xy(pred, q6.node[w]) + [tuple(svc_xy[svc_ids.index(q6.svc_id[w])])]
sidx = svc_ids.index(q6.straight_svc[w])
worst = gpd.GeoDataFrame({"kind": ["point", "straight_line", "network_route"],
                          "metres": [0, float(q6.straight_m[w]), float(q6.net_dist_m[w])]},
                         geometry=[Point(pts[w]), LineString([tuple(pts[w]), tuple(svc_xy[sidx])]), LineString(route)], crs=EPSG)
write(worst, "q6_worst", EPSG)
q6out = gpd.GeoDataFrame(q6.drop(columns=["node"]), geometry=[Point(p) for p in pts], crs=EPSG)
write(q6out, "q6_points", EPSG)
q6.drop(columns=["node"]).to_csv(OUT / "q6_samples.csv", index=False)
res["q6"]["worst_point_lonlat"] = list(to_ll.transform(*pts[w]))
print("Q6", res["q6"])

# ---------- population points (100 m pixels or building proxy) ----------
if c["population"]["source"] == "worldpop":
    with rasterio.open(ROOT / c["population"]["raster"]) as src:
        arr, tr = rasterio.mask.mask(src, [mapping(area)], crop=True, filled=True, nodata=-99999)
    arr = arr[0]
    rows, cols = np.nonzero(np.isfinite(arr) & (arr > 0))
    xs, ys = raster_xy(tr, rows, cols)
    pop = pd.DataFrame({"lon": xs, "lat": ys, "pop": arr[rows, cols].astype(float)})
    res["population_source"] = "WorldPop 100 m raster"
else:
    b = gpd.read_file(RAW / "buildings.gpkg")
    NON_RES = {"industrial", "commercial", "retail", "warehouse", "service", "hospital", "school", "university",
               "kindergarten", "civic", "office", "transportation", "train_station", "parking", "garage", "garages",
               "carport", "roof", "shed", "church", "mosque", "temple", "government", "public"}
    b = b[~b.building.isin(NON_RES)]
    b = b[b.geometry.representative_point().within(area)]
    bu = b.to_crs(EPSG)
    w_ = bu.geometry.area * bu["levels"].fillna(1).clip(lower=1)
    cen = bu.geometry.representative_point().to_crs(4326)
    pop = pd.DataFrame({"lon": cen.x, "lat": cen.y, "pop": w_.values})
    res["population_source"] = "PROXY: building footprint area x levels (relative weights, not people)"
pop["x"], pop["y"] = to_utm.transform(pop.lon.values, pop.lat.values)
TOT = float(pop["pop"].sum())
if TOT <= 0:
    raise ValueError("Population raster contains no positive population values.")

print("Estimated population:", round(TOT))
print("Population pixels:", len(pop))
pxy = pop[["x", "y"]].to_numpy()
d, _ = net.nearest_service(svc_ids, svc_xy, pxy)
pop["net_m"] = d["net_dist_m"].to_numpy(); pop["svc_id"] = d["svc_id"].to_numpy()
pop["str_m"], _ = straight_nearest(svc_ids, svc_xy, pxy)
pop["net_m"] = pop.net_m.replace(np.inf, 99999)

def beyond(dist, thr, weights=None):
    wts = pop["pop"] if weights is None else weights
    return float(wts[dist > thr].sum() / wts.sum() * 100)

res["total_population"] = TOT
res["q7_pixel"] = {"beyond_network_pct": beyond(pop.net_m, THR), "beyond_buffer_pct": beyond(pop.str_m, THR),
                   "n_pixels": int(len(pop))}
res["q8"] = {"beyond_network_pct_48": beyond(pop.net_m, THR),
             "beyond_network_pct_36": beyond(pop.net_m, THR_SLOW)}
res["q8"]["points_lost"] = res["q8"]["beyond_network_pct_36"] - res["q8"]["beyond_network_pct_48"]
res["q7_pixel"]["beyond_buffer_pct_36"] = beyond(pop.str_m, THR_SLOW)
pg = gpd.GeoDataFrame(pop, geometry=gpd.points_from_xy(pop.lon, pop.lat), crs=4326)
write(pg[["pop", "net_m", "str_m", "svc_id", "geometry"]], "pop_points", 4326)

# ---------- H3 hex grids ----------
def hex_table(res_):
    cells = set(h3.geo_to_cells(area, res_)) | {h3.latlng_to_cell(la, lo, res_) for la, lo in zip(pop.lat, pop.lon)}
    cells = sorted(cells)
    cen = np.array([h3.cell_to_latlng(cc) for cc in cells])             # (lat, lon)
    cx, cy = to_utm.transform(cen[:, 1], cen[:, 0])
    dd, _ = net.nearest_service(svc_ids, svc_xy, np.c_[cx, cy])
    st, _ = straight_nearest(svc_ids, svc_xy, np.c_[cx, cy])
    pcell = pop.assign(h3=[h3.latlng_to_cell(la, lo, res_) for la, lo in zip(pop.lat, pop.lon)])
    pcell["b48"] = pcell["pop"].where(pcell.net_m > THR, 0.0)
    pcell["b36"] = pcell["pop"].where(pcell.net_m > THR_SLOW, 0.0)
    agg = pcell.groupby("h3")[["pop", "b48", "b36"]].sum()
    df = pd.DataFrame({"h3": cells, "dist_m": dd.net_dist_m.replace(np.inf, 99999).to_numpy(),
                       "straight_m": st, "nearest_svc": dd.svc_id.to_numpy()}).set_index("h3")
    df = df.join(agg).fillna({"pop": 0, "b48": 0, "b36": 0}).reset_index()
    df["covered_48"] = df.dist_m <= THR
    df["covered_36"] = df.dist_m <= THR_SLOW
    df = df.rename(columns={"b48": "pop_beyond_48", "b36": "pop_beyond_36"})
    df["pop_lost_when_slow"] = df.pop_beyond_36 - df.pop_beyond_48
    geom = [Polygon([(lng, lat) for lat, lng in h3.cell_to_boundary(cc)]) for cc in df.h3]
    g = gpd.GeoDataFrame(df, geometry=geom, crs=4326)
    populated = g[g["pop"] > 0]
    worst = populated.loc[populated.dist_m.idxmax()]
    out = {"n_cells": int(len(g)), "n_populated": int(len(populated)),
           "beyond_network_pct_cell_centre": float(populated.loc[~populated.covered_48, "pop"].sum() / populated["pop"].sum() * 100),
           "beyond_network_pct_cell_centre_36": float(populated.loc[~populated.covered_36, "pop"].sum() / populated["pop"].sum() * 100),
           "worst_cell_h3": worst.h3, "worst_cell_dist_m": float(worst.dist_m), "worst_cell_pop": float(worst["pop"]),
           "top5_cells_lost_when_slow": populated.nlargest(5, "pop_lost_when_slow")[["h3", "pop_lost_when_slow"]].to_dict("records")}
    return g, out

res["q7_h3"] = {}
for r_ in c["h3_resolutions"]:
    g, out = hex_table(r_)
    res["q7_h3"][str(r_)] = out
    write(g, f"hex_res{r_}", 4326)
    print(f"H3 res {r_}:", out["n_cells"], "cells; beyond (cell-centre):", round(out["beyond_network_pct_cell_centre"], 1), "%")

# ---------- ward / subzone / village units (MAUP) ----------
uf = ROOT / c["area"]["units_file"]
units = gpd.read_file(uf).to_crs(4326) if uf.exists() else gpd.read_file(RAW / "area.gpkg").to_crs(4326)
name_f = c["area"]["units_name_field"] if uf.exists() and c["area"]["units_name_field"] in units.columns else None
units = units[units.geometry.intersects(area)].reset_index(drop=True)
units["unit"] = units[name_f] if name_f else [f"unit_{i}" for i in range(len(units))]
rep = units.geometry.representative_point()
ux, uy = to_utm.transform(rep.x.values, rep.y.values)
ud, _ = net.nearest_service(svc_ids, svc_xy, np.c_[ux, uy])
units["dist_m"] = ud.net_dist_m.replace(np.inf, 99999).to_numpy()
j = gpd.sjoin(pg[["pop", "net_m", "geometry"]], units[["unit", "geometry"]], predicate="within")
print("Population pixels assigned to subzones:", j["pop"].count())
print("Unique population pixels assigned:", j.index.nunique())
print("Total population in subzones:", round(j["pop"].sum()))
print("Total population in raster:", round(TOT))
agg = j.groupby("unit")["pop"].sum()
units["pop"] = units["unit"].map(agg).fillna(0)
units["covered_48"] = units.dist_m <= THR
units["pop_beyond_pixel_level"] = units["unit"].map(j[j.net_m > THR].groupby("unit")["pop"].sum()).fillna(0)
res["q7_units"] = {"scheme": name_f or "area polygons", "n_units": int(len(units)),
                   "beyond_network_pct_unit_centre": (
    float(units.loc[~units.covered_48, "pop"].sum()
          / units["pop"].sum() * 100)
    if units["pop"].sum() > 0 else 0.0
)}
write(units[["unit", "pop", "dist_m", "covered_48", "pop_beyond_pixel_level", "geometry"]], "units_access", 4326)
units.drop(columns="geometry").to_csv(OUT / "q7_units.csv", index=False)


# ---------- isochrones vs buffers ----------
print("Building combined network isochrone for all services...")

iso_union = service_isochrone_union(
    net, edges, svc_xy, THR
)

print("Building combined straight-line buffers...")

buf_union = shapely.union_all(
    [Point(p).buffer(THR) for p in svc_xy]
)

u = gpd.GeoDataFrame(
    {
        "kind": ["network_isochrone", "straight_buffer"],
        "area_km2": [
            iso_union.area / 1e6,
            buf_union.area / 1e6
        ]
    },
    geometry=[iso_union, buf_union],
    crs=EPSG
)

res["isochrone_area_km2"] = float(iso_union.area / 1e6)
res["buffer_area_km2"] = float(buf_union.area / 1e6)

write(u.iloc[[0]].copy(), "isochrone_union", EPSG)
write(u.iloc[[1]].copy(), "buffer_union", EPSG)

print("Network isochrone area:", round(iso_union.area / 1e6, 3), "km²")
print("Straight buffer area:", round(buf_union.area / 1e6, 3), "km²")


# ---------- headline stats for the client ----------
b = gpd.GeoSeries([area], crs=4326).total_bounds
res["bbox"] = [float(x) for x in b]
res["center"] = [float((b[0] + b[2]) / 2), float((b[1] + b[3]) / 2)]
res["n_services_in_area"] = int(svc.in_area.sum())
json.dump(res, open(OUT / "results.json", "w"), indent=2)
json.dump(res, open(ROOT / "client" / "public" / "data" / "stats.json", "w"), indent=2)
print(json.dumps(res, indent=2))
