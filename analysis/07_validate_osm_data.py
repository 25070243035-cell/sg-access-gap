
import geopandas as gpd
import osmnx as ox
import networkx as nx

# Load study area
area = gpd.read_file("data/raw/area.gpkg").to_crs(4326)

# Load buildings
buildings = gpd.read_file("data/raw/buildings.gpkg")

# Load walking network
G = ox.load_graphml("data/raw/walk.graphml")

# Network nodes as GeoDataFrame
nodes, edges = ox.graph_to_gdfs(G)

print("\n========== BUILDING VALIDATION ==========")
print("Buildings:", len(buildings))
print("CRS:", buildings.crs)
print("Invalid geometries:", int((~buildings.geometry.is_valid).sum()))
print("Empty geometries:", int(buildings.geometry.is_empty.sum()))
print("Unique OSM IDs:", buildings.osm_id.nunique())

print("\n========== WALKING NETWORK ==========")
print("Nodes:", len(nodes))
print("Edges:", len(edges))
print("Weakly connected components:",
      nx.number_weakly_connected_components(G))

print("\n========== STUDY AREA COVERAGE ==========")
print("Buildings intersecting study area:",
      int(buildings.intersects(area.geometry.union_all()).sum()))

print("Network nodes inside study area:",
      int(nodes.within(area.geometry.union_all()).sum()))

print("\n========== DATA EXTENTS ==========")
print("Building bounds:", buildings.total_bounds)
print("Network bounds:", nodes.total_bounds)
print("Study area bounds:", area.total_bounds)
