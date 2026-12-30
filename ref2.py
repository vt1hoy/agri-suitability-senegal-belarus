from pathlib import Path

import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.windows import Window
import numpy as np


# =========================
# PATHS
# =========================

SRC_TIF = Path(r"output/soil_4326_3/soil_score.tif")

REF_TIF = Path(r"output/ref.tif")

OUT_TIF = Path(r"results/soil_score.tif")


# =========================
# SETTINGS
# =========================

# Для DEM / soil / climate:
# RESAMPLING = Resampling.bilinear

# Для crop / landcover / classes: nearest
RESAMPLING = Resampling.bilinear

NODATA = -9999


def main():
    OUT_TIF.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(REF_TIF) as ref, rasterio.open(SRC_TIF) as src:
        profile = ref.profile.copy()

        profile.update(
            driver="GTiff",
            count=1,
            dtype="float32",
            nodata=NODATA,
            compress="DEFLATE",
            predictor=2,
            tiled=True,
            blockxsize=512,
            blockysize=512,
            BIGTIFF="IF_SAFER"
        )

        with rasterio.open(OUT_TIF, "w", **profile) as dst:
            for _, window in dst.block_windows(1):
                dst_transform = ref.window_transform(window)

                dst_arr = np.full(
                    (window.height, window.width),
                    NODATA,
                    dtype="float32"
                )

                reproject(
                    source=rasterio.band(src, 1),
                    destination=dst_arr,
                    src_transform=src.transform,
                    src_crs=src.crs,
                    src_nodata=src.nodata,
                    dst_transform=dst_transform,
                    dst_crs=ref.crs,
                    dst_nodata=NODATA,
                    resampling=RESAMPLING,
                )

                # Маска по ref.tif:
                # где ref имеет NoData, там итоговый слой тоже NoData
                ref_mask = ref.read_masks(1, window=window)
                dst_arr[ref_mask == 0] = NODATA

                dst.write(dst_arr, 1, window=window)

    print(f"Done: {OUT_TIF}")


if __name__ == "__main__":
    main()