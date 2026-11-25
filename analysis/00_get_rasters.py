"""Download SRTM DEM (30 m) and WorldPop population (100 m), clip both to the study area + margin."""
import gzip, shutil, requests
import geopandas as gpd, rasterio, rasterio.mask
from shapely.geometry import mapping
from common import cfg, RAW

c = cfg()
area = gpd.read_file(RAW / "area.gpkg").to_crs(4326)
margin = gpd.GeoSeries(area.geometry, crs=4326).to_crs(c["utm_epsg"]).buffer(c["margin_m"]).to_crs(4326).union_all()

def get(url, dest):
    if dest.exists():
        return
    print("downloading", url)
    r = requests.get(url, stream=True, timeout=120)
    r.raise_for_status()
    with open(dest, "wb") as f:
        shutil.copyfileobj(r.raw, f)


def clip(src_path, out_path, geom):
    with rasterio.open(src_path) as src:
        arr, tr = rasterio.mask.mask(
            src,
            [mapping(geom)],
            crop=True,
            nodata=src.nodata if src.nodata is not None else -32768
        )

        meta = src.meta.copy()

        # Save the cropped raster as GeoTIFF, not SRTMHGT
        meta.update(
            driver="GTiff",
            height=arr.shape[1],
            width=arr.shape[2],
            transform=tr,
            compress="deflate"
        )

        if meta.get("nodata") is None:
            meta["nodata"] = -32768

        with rasterio.open(out_path, "w", **meta) as dst:
            dst.write(arr)

    print("wrote", out_path)


# --- DEM: public SRTM tile on AWS (no login). Tile N01E103 covers lon 103-104, lat 1-2.
lon, lat = area.union_all().centroid.x, area.union_all().centroid.y
tile = f"{'N' if lat >= 0 else 'S'}{int(abs(lat // 1)):02d}{'E' if lon >= 0 else 'W'}{int(abs(lon // 1)):03d}"
gz = RAW / f"{tile}.hgt.gz"
hgt = RAW / f"{tile}.hgt"
get(f"https://elevation-tiles-prod.s3.amazonaws.com/skadi/{tile[:3]}/{tile}.hgt.gz", gz)
if not hgt.exists():
    with gzip.open(gz, "rb") as fi, open(hgt, "wb") as fo:
        shutil.copyfileobj(fi, fo)
clip(hgt, RAW / "dem_area.tif", margin)

# --- WorldPop 2020, 100 m, Singapore (verify the URL on worldpop.org if it 404s)
if c["population"]["source"] == "worldpop":
    raw_pop = RAW / "sgp_ppp_2020.tif"
    get("https://data.worldpop.org/GIS/Population/Global_2000_2020/2020/SGP/sgp_ppp_2020.tif", raw_pop)
    clip(raw_pop, RAW / "pop_area.tif", margin)
