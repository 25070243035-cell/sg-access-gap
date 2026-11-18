"""Network-access maths (kept free of I/O so it can be unit-tested and explained at the viva)."""
import math
import networkx as nx
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

SRC = "__SRC__"          # virtual super-source: one Dijkstra run answers "nearest service" for every node


class Network:
    """Undirected walking graph in a metric CRS. Edge attribute 'length' is in metres."""

    def __init__(self, U, xy_by_node):
        self.U = U
        self.xy_of = xy_by_node
        self.node_ids = np.array(list(xy_by_node.keys()))
        self.xy = np.array([xy_by_node[n] for n in self.node_ids], dtype=float)
        self.tree = cKDTree(self.xy)

    @classmethod
    def from_osmnx(cls, G_proj):
        U = nx.Graph()
        xy = {}
        for n, d in G_proj.nodes(data=True):
            U.add_node(n)
            xy[n] = (d["x"], d["y"])
        for u, v, d in G_proj.edges(data=True):
            L = float(d["length"])
            if U.has_edge(u, v):
                U[u][v]["length"] = min(U[u][v]["length"], L)   # keep shortest of parallel edges
            else:
                U.add_edge(u, v, length=L)
        return cls(U, xy)

    def snap(self, pts_xy):
        """Nearest graph node of each point, plus the straight 'last-metres' offset."""
        d, i = self.tree.query(np.asarray(pts_xy, dtype=float))
        return self.node_ids[i].tolist(), d

    def nearest_service(self, svc_ids, svc_xy, pts_xy):
        """For every point: network distance (m) to the nearest service and which service it is.
        Total = point->node offset + shortest path + node->service offset."""
        U = self.U
        s_nodes, s_off = self.snap(svc_xy)
        U.add_node(SRC)
        virt = []
        for sid, n, off in zip(svc_ids, s_nodes, s_off):
            v = ("svc", sid)
            U.add_edge(SRC, v, length=0.0)
            U.add_edge(v, n, length=float(off))
            virt.append(v)
        try:
            pred, dist = nx.dijkstra_predecessor_and_distance(U, SRC, weight="length")
        finally:
            U.remove_nodes_from([SRC] + virt)
        label = {}
        for n in dist:                      # finalisation order: predecessors come first
            if n == SRC:
                continue
            p = pred[n][0]
            label[n] = n[1] if p == SRC else label[p]
        pn, po = self.snap(pts_xy)
        d = np.array([dist.get(n, np.inf) for n in pn]) + po
        df = pd.DataFrame({"net_dist_m": d, "svc_id": [label.get(n) for n in pn],
                           "snap_m": po, "node": pn})
        return df, pred

    def route_xy(self, pred, node):
        """Coordinates of the shortest route from `node` back to its nearest service's node."""
        path = [node]
        while True:
            p = pred[path[-1]][0]
            if p == SRC:
                break
            path.append(p)
        return [self.xy_of[n] for n in path if not isinstance(n, tuple)]


def straight_nearest(svc_ids, svc_xy, pts_xy):
    """Euclidean nearest service (what the earlier project did, but in metres on UTM)."""
    d, i = cKDTree(np.asarray(svc_xy, dtype=float)).query(np.asarray(pts_xy, dtype=float))
    return d, np.asarray(svc_ids, dtype=object)[i]


def service_isochrones(net, edges_gdf, svc_ids, svc_xy, thr_m, buffer_m=40):
    """One walking-isochrone polygon per service: all street edges reachable within thr_m,
    buffered by buffer_m (an edge-buffer isochrone; documented in S3)."""
    import shapely
    from shapely.geometry import Point
    nodes, offs = net.snap(svc_xy)
    eu = edges_gdf["u"].to_numpy()
    ev = edges_gdf["v"].to_numpy()
    geoms = edges_gdf.geometry.values
    out = []
    for sid, n, off, xy in zip(svc_ids, nodes, offs, svc_xy):
        reach = nx.single_source_dijkstra_path_length(net.U, n, cutoff=max(thr_m - off, 0), weight="length")
        keys = np.fromiter(reach.keys(), dtype=eu.dtype)
        m = np.isin(eu, keys) & np.isin(ev, keys)
        parts = list(geoms[m]) + [Point(xy).buffer(1)]
        out.append((sid, shapely.union_all(parts).buffer(buffer_m)))
    return out


def worst_ratio(df):
    r = df["net_dist_m"] / df["straight_m"].where(df["straight_m"] > 0)
    return r
