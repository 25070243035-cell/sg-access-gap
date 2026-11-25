import os
import rasterio

path = "data/raw/pop_area.tif"

if not os.path.exists(path):
    print("Population raster not found:", path)
else:
    with rasterio.open(path) as src:
        print("Raster:", path)
        print("CRS:", src.crs)
        print("Dimensions:", src.width, "x", src.height)
        print("Bands:", src.count)
        print("Resolution:", src.res)
        print("Bounds:", src.bounds)
        print("NoData:", src.nodata)
        print("Data type:", src.dtypes)
