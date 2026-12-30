import rasterio
import numpy as np

path = r"output/croap/landcover_score.tif"

with rasterio.open(path) as src:
    print("dtype:", src.dtypes[0])
    print("nodata:", src.nodata)
    print("crs:", src.crs)
    print("shape:", src.width, src.height)

    arr = src.read(1, masked=False)

    finite = np.isfinite(arr)
    print("finite:", finite.sum())
    print("nonfinite:", (~finite).sum())

    print("raw min:", np.nanmin(arr))
    print("raw max:", np.nanmax(arr))

    valid = arr[(arr != src.nodata) & np.isfinite(arr)]
    print("valid min:", valid.min())
    print("valid max:", valid.max())
    print("unique:", np.unique(valid)[:30])