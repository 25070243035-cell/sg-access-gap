
"""
Phase 1a: Study area polygon + OSM healthcare services,
buildings and walking network.

Download coverage:
- Healthcare services: Study area + 2 km
- Buildings: Study area + 500 m
- Walking network: Study area + 2 km
"""

import geopandas as gpd
import pandas as pd
import osmnx as ox

from shapely.ops import unary_union

# Shapely compatibility
try:
    from shapely import make_valid
except ImportError:
    try:
        from shapely.validation import make_valid
    except ImportError:
        make_valid = None

from common import cfg, ROOT, RAW


# ============================================================
# 0. CONFIGURATION
# ============================================================

print("\n========== CONFIGURATION ==========")

c = cfg()

EPSG = c["utm_epsg"]

ox.settings.use_cache = True
ox.settings.log_console = False
ox.settings.overpass_url = "https://overpass.kumi.systems/api"
# Correct OSMnx 2.x timeout configuration
ox.settings.requests_timeout = 300
ox.settings.use_cache = True
ox.settings.overpass_rate_limit = True

RAW.mkdir(parents=True, exist_ok=True)

print("UTM EPSG:", EPSG)
print("Raw data directory:", RAW)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def norm(df):
    """
    Normalize OSMnx feature index.

    Supports common OSMnx 1.x and 2.x index formats.
    """

    df = df.reset_index()

    rename = {
        "element_type": "element",
        "id": "osmid"
    }

    df = df.rename(columns=rename)

    if "element" not in df.columns:
        raise ValueError(
            "OSM element type column missing. "
            f"Columns found: {list(df.columns)}"
        )

    if "osmid" not in df.columns:
        raise ValueError(
            "OSM ID column missing. "
            f"Columns found: {list(df.columns)}"
        )

    return df


def repair_geometry(geom):
    """
    Repair invalid geometry with Shapely compatibility.
    """

    if geom is None or geom.is_empty:
        return None

    if geom.is_valid:
        return geom

    if make_valid is not None:
        return make_valid(geom)

    # Fallback for older Shapely installations
    return geom.buffer(0)


def save_gpkg(gdf, path):
    """
    Save GeoDataFrame to GeoPackage.
    """

    if path.exists():
        path.unlink()

    gdf.to_file(path, driver="GPKG")


def osm_identifier(df):
    """
    Create unique OSM identifiers.
    """

    return (
        df["element"].astype(str)
        + "/"
        + df["osmid"].astype(str)
    )


# ============================================================
# 1. STUDY AREA
# ============================================================

print("\n========== 1. STUDY AREA ==========")

a = c["area"]

boundary_file = ROOT / a["boundary_file"]

if boundary_file.exists():

    print("Loading boundary file:", boundary_file)

    g = gpd.read_file(boundary_file)

    if g.crs is None:
        raise SystemExit(
            "Boundary file has no CRS. "
            "Please define its coordinate reference system."
        )

    g = g.to_crs(4326)

    # Optional boundary attribute filtering
    if a.get("boundary_values"):

        field = a["boundary_field"]

        if field not in g.columns:
            raise SystemExit(
                f"Field '{field}' not found. "
                f"Available fields: {list(g.columns)}"
            )

        wanted = {
            str(value).upper()
            for value in a["boundary_values"]
        }

        g = g[
            g[field].astype(str).str.upper().isin(wanted)
        ].copy()

        if g.empty:
            raise SystemExit(
                "No polygons matched boundary_values."
            )

else:

    print(
        "Boundary file not found. "
        "Using Nominatim:",
        a["nominatim_queries"]
    )

    g = ox.geocode_to_gdf(
        a["nominatim_queries"]
    ).to_crs(4326)


# Repair geometries
valid_geometries = []

for geom in g.geometry:

    repaired = repair_geometry(geom)

    if repaired is not None and not repaired.is_empty:
        valid_geometries.append(repaired)

if not valid_geometries:
    raise SystemExit(
        "No valid boundary geometries found."
    )


# Merge polygons
area = unary_union(valid_geometries)

if area.is_empty:
    raise SystemExit(
        "Study area geometry is empty."
    )

if not area.is_valid:
    area = repair_geometry(area)

# Save study area
area_gdf = gpd.GeoDataFrame(
    {"name": [a["name"]]},
    geometry=[area],
    crs=4326
)

save_gpkg(
    area_gdf,
    RAW / "area.gpkg"
)

print("Study area:", a["name"])
print("Study area saved successfully.")


# ============================================================
# 1A. CREATE BUFFER POLYGONS
# ============================================================

print("\nCreating download buffers...")

# Convert to projected coordinate system
area_utm = (
    gpd.GeoSeries(
        [area],
        crs=4326
    )
    .to_crs(EPSG)
    .iloc[0]
)

# Study area + 2 km
margin_m = c.get("margin_m", 2000)

margin_utm = area_utm.buffer(margin_m)

margin_poly = (
    gpd.GeoSeries(
        [margin_utm],
        crs=EPSG
    )
    .to_crs(4326)
    .iloc[0]
)

# Study area + 500 m
b500_utm = area_utm.buffer(500)

b500_poly = (
    gpd.GeoSeries(
        [b500_utm],
        crs=EPSG
    )
    .to_crs(4326)
    .iloc[0]
)

print("Healthcare and walking buffer:", margin_m, "m")
print("Building buffer: 500 m")


# ============================================================
# 2. HEALTHCARE SERVICES
# ============================================================

print("\n========== 2. HEALTHCARE SERVICES ==========")

services_file = RAW / "services.gpkg"

if services_file.exists():

    print("Existing healthcare dataset found.")

    svc = gpd.read_file(services_file)

    if svc.crs is None:
        raise SystemExit(
            "Existing services.gpkg has no CRS."
        )

    svc = svc.to_crs(4326)

    print(
        "Reusing existing healthcare records:",
        len(svc)
    )

else:

    print("Downloading healthcare services from OSM...")

    raw = norm(
        ox.features_from_polygon(
            margin_poly,
            c["service"]["tags"]
        )
    )

    # Ensure required columns exist
    for col in [
        "name",
        "amenity",
        "healthcare"
    ]:

        if col not in raw.columns:
            raw[col] = None

    # Create OSM identifiers
    raw["osm_id"] = osm_identifier(raw)

    # Preserve original geometry type
    raw["source_geom"] = raw.geometry.geom_type

    # Convert non-point features to representative points
    raw["geometry"] = raw.geometry.apply(
        lambda geom: (
            geom
            if geom.geom_type == "Point"
            else geom.representative_point()
        )
    )

    # Classify services
    raw["type"] = (
        raw["amenity"]
        .fillna(raw["healthcare"])
        .fillna("other")
    )

    # Remove duplicate OSM records
    raw = raw.drop_duplicates(
        subset="osm_id"
    ).copy()

    # Remove duplicate named locations
    raw["_key"] = (
        raw["name"].fillna("").astype(str).str.lower()
        + "_"
        + raw.geometry.x.round(6).astype(str)
        + "_"
        + raw.geometry.y.round(6).astype(str)
    )

    raw = raw.drop_duplicates(
        subset="_key"
    ).copy()

    # Create GeoDataFrame
    svc = gpd.GeoDataFrame(
        raw[
            [
                "osm_id",
                "element",
                "name",
                "type",
                "source_geom",
                "geometry"
            ]
        ],
        geometry="geometry",
        crs=4326
    )

    # Identify services inside study area
    svc["in_area"] = svc.geometry.within(area)

    save_gpkg(
        svc,
        services_file
    )


# Recalculate study-area membership for existing data
if "in_area" not in svc.columns:

    svc["in_area"] = svc.geometry.within(area)

    save_gpkg(
        svc,
        services_file
    )

print("Healthcare features:", len(svc))
print(
    "Inside study area:",
    int(svc["in_area"].sum())
)
print(
    "Outside study area:",
    int((~svc["in_area"]).sum())
)



# ============================================================
# 3. BUILDINGS
# STUDY AREA + 500 METRES
# Download in smaller tiles with retry and resume support
# ============================================================

print("\n========== 3. BUILDINGS ==========")

import time
import requests

from shapely.geometry import box

buildings_file = RAW / "buildings.gpkg"

# Temporary files for interrupted downloads
temp_buildings_file = RAW / "buildings_partial.gpkg"
progress_file = RAW / "buildings_tiles_done.txt"

if buildings_file.exists():

    print("Existing buildings dataset found.")

    b = gpd.read_file(buildings_file).to_crs(4326)

    print("Reusing existing buildings:", len(b))

else:

    print("Downloading buildings from OSM...")
    print("Using 1 km spatial tiles.")

    # --------------------------------------------------------
    # Download settings
    # --------------------------------------------------------

    TILE_SIZE = 1000
    MAX_RETRIES = 3

    # Create a grid in projected coordinates
    minx, miny, maxx, maxy = b500_utm.bounds

    x_values = range(
        int(minx // TILE_SIZE) * TILE_SIZE,
        int(maxx // TILE_SIZE + 1) * TILE_SIZE,
        TILE_SIZE
    )

    y_values = range(
        int(miny // TILE_SIZE) * TILE_SIZE,
        int(maxy // TILE_SIZE + 1) * TILE_SIZE,
        TILE_SIZE
    )

    tiles = []

    for ix, x in enumerate(x_values):

        for iy, y in enumerate(y_values):

            tile = box(
                x,
                y,
                x + TILE_SIZE,
                y + TILE_SIZE
            )

            clipped = tile.intersection(b500_utm)

            if clipped.is_empty:
                continue

            tiles.append(
                (f"{ix}_{iy}", clipped)
            )

    print("Total download tiles:", len(tiles))

    # --------------------------------------------------------
    # Resume previous download if available
    # --------------------------------------------------------

    completed = set()

    if progress_file.exists():

        completed = set(
            progress_file.read_text().splitlines()
        )

        print(
            "Previously completed tiles:",
            len(completed)
        )

    if temp_buildings_file.exists():

        b_partial = gpd.read_file(
            temp_buildings_file
        )

        b_partial = b_partial.to_crs(4326)

        print(
            "Recovered partial buildings:",
            len(b_partial)
        )

    else:

        b_partial = gpd.GeoDataFrame(
            columns=[
                "osm_id",
                "building",
                "name",
                "levels",
                "geometry"
            ],
            geometry="geometry",
            crs=4326
        )

    # --------------------------------------------------------
    # Download individual tiles
    # --------------------------------------------------------

    for tile_number, (tile_id, tile_geom) in enumerate(
        tiles,
        start=1
    ):

        if tile_id in completed:

            print(
                f"[{tile_number}/{len(tiles)}] "
                f"Skipping completed tile {tile_id}"
            )

            continue

        print(
            f"\n[{tile_number}/{len(tiles)}] "
            f"Downloading tile {tile_id}..."
        )

        tile_4326 = (
            gpd.GeoSeries(
                [tile_geom],
                crs=EPSG
            )
            .to_crs(4326)
            .iloc[0]
        )

        success = False

        for attempt in range(1, MAX_RETRIES + 1):

            try:

                raw_b = norm(
                    ox.features_from_polygon(
                        tile_4326,
                        {"building": True}
                    )
                )

                # Keep polygon buildings only
                raw_b = raw_b[
                    raw_b.geometry.geom_type.isin(
                        ["Polygon", "MultiPolygon"]
                    )
                ].copy()

                # Create OSM identifiers
                raw_b["osm_id"] = osm_identifier(raw_b)

                # Ensure required columns exist
                for col in [
                    "name",
                    "building",
                    "building:levels"
                ]:

                    if col not in raw_b.columns:
                        raw_b[col] = None

                raw_b["levels"] = pd.to_numeric(
                    raw_b["building:levels"],
                    errors="coerce"
                )

                raw_b["building"] = (
                    raw_b["building"]
                    .fillna("yes")
                    .astype(str)
                )

                tile_b = gpd.GeoDataFrame(
                    raw_b[
                        [
                            "osm_id",
                            "building",
                            "name",
                            "levels",
                            "geometry"
                        ]
                    ],
                    geometry="geometry",
                    crs=4326
                ).drop_duplicates("osm_id")

                # Combine with previously downloaded tiles
                if not tile_b.empty:

                    b_partial = gpd.GeoDataFrame(
                        pd.concat(
                            [b_partial, tile_b],
                            ignore_index=True
                        ),
                        geometry="geometry",
                        crs=4326
                    )

                    b_partial = b_partial.drop_duplicates(
                        subset="osm_id"
                    )

                    # Save progress after each successful tile
                    if temp_buildings_file.exists():
                        temp_buildings_file.unlink()

                    b_partial.to_file(
                        temp_buildings_file,
                        driver="GPKG"
                    )

                # Mark tile completed, including empty tiles
                with open(
                    progress_file,
                    "a",
                    encoding="utf-8"
                ) as f:

                    f.write(tile_id + "\n")

                completed.add(tile_id)

                print(
                    "Tile successful. Buildings collected:",
                    len(b_partial)
                )

                success = True
                break

            except (
                requests.exceptions.RequestException,
                TimeoutError
            ) as error:

                print(
                    f"Attempt {attempt}/{MAX_RETRIES} failed:",
                    str(error)[:250]
                )

                if attempt < MAX_RETRIES:

                    wait = 20 * attempt

                    print(
                        f"Waiting {wait} seconds before retry..."
                    )

                    time.sleep(wait)

        if not success:

            raise SystemExit(
                f"Tile {tile_id} failed after "
                f"{MAX_RETRIES} attempts.\n"
                "Partial data has been preserved. "
                "Run the script again to resume."
            )

    # --------------------------------------------------------
    # Finalize buildings dataset
    # --------------------------------------------------------

    if b_partial.empty:

        raise SystemExit(
            "No building features were downloaded. "
            "Check the Overpass API and study area."
        )

    b = b_partial.drop_duplicates(
        subset="osm_id"
    ).copy()

    # Save final buildings file
    if buildings_file.exists():
        buildings_file.unlink()

    b.to_file(
        buildings_file,
        driver="GPKG"
    )

    print("\nBuildings download completed.")

    print("Unique buildings:", len(b))

    # Remove temporary files after successful completion
    if temp_buildings_file.exists():
        temp_buildings_file.unlink()

    if progress_file.exists():
        progress_file.unlink()

print("\nFinal buildings:", len(b))


# ============================================================
# 4. WALKING NETWORK
# STUDY AREA + 2 KM
# ============================================================

print("\n========== 4. WALKING NETWORK ==========")

graph_file = RAW / "walk.graphml"

if graph_file.exists():

    print("Existing walking network found.")

    G = ox.load_graphml(
        graph_file
    )

    print("Reusing existing walking network.")

else:

    print("Downloading walking network from OSM...")
    print("This may take several minutes.")

    G = ox.graph_from_polygon(
        margin_poly,
        network_type="walk",
        simplify=True
    )

    ox.save_graphml(
        G,
        graph_file
    )

print(
    "Walking network nodes:",
    len(G.nodes)
)

print(
    "Walking network edges:",
    len(G.edges)
)


# ============================================================
# 5. FINAL SUMMARY
# ============================================================

print("\n========== PHASE 1a COMPLETE ==========")

print("\nSTUDY AREA")
print("Name:", a["name"])
print("CRS: EPSG:4326")
print("UTM EPSG:", EPSG)

print("\nHEALTHCARE")
print("Total services:", len(svc))
print(
    "Inside study area:",
    int(svc["in_area"].sum())
)

print("\nBUILDINGS")
print("Total buildings:", len(b))

print("\nWALKING NETWORK")
print("Nodes:", len(G.nodes))
print("Edges:", len(G.edges))

print("\nOUTPUT FILES")

output_files = [
    "area.gpkg",
    "services.gpkg",
    "buildings.gpkg",
    "walk.graphml"
]

for filename in output_files:

    path = RAW / filename

    if path.exists():

        size_kb = path.stat().st_size / 1024

        print(
            f"OK: {filename} "
            f"({size_kb:.2f} KB)"
        )

    else:

        print(
            f"MISSING: {filename}"
        )

print("\n========================================")
print("PHASE 1a FINISHED SUCCESSFULLY")
print("========================================")
