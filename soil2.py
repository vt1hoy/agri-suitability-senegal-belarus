import rasterio
import numpy as np
from pathlib import Path


# ============================================================
# INPUTS: укажи 3 файла одной переменной
# ============================================================

INPUT_0_5 = r"output/soil_4326/belarus_phh2o_0-5cm_mean_4326.tif"
INPUT_5_15 = r"output/soil_4326/belarus_phh2o_5-15cm_mean_4326.tif"
INPUT_15_30 = r"output/soil_4326/belarus_phh2o_15-30cm_mean_4326.tif"

OUTPUT = r"output/soil_4326_2/senegal_phh2o_0_30cm_weighted_mean.tif"


# ============================================================
# SETTINGS
# ============================================================

OUTPUT_NODATA = -9999.0


def main():
    output_path = Path(OUTPUT)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(INPUT_0_5) as src1, \
         rasterio.open(INPUT_5_15) as src2, \
         rasterio.open(INPUT_15_30) as src3:

        # Проверка, что сетка одинаковая
        if src1.shape != src2.shape or src1.shape != src3.shape:
            raise ValueError("Rasters have different shapes")

        if src1.transform != src2.transform or src1.transform != src3.transform:
            raise ValueError("Rasters have different transforms")

        if src1.crs != src2.crs or src1.crs != src3.crs:
            raise ValueError("Rasters have different CRS")

        a = src1.read(1).astype(np.float32)
        b = src2.read(1).astype(np.float32)
        c = src3.read(1).astype(np.float32)

        nodata1 = src1.nodata
        nodata2 = src2.nodata
        nodata3 = src3.nodata

        invalid = ~np.isfinite(a) | ~np.isfinite(b) | ~np.isfinite(c)

        if nodata1 is not None:
            invalid |= a == nodata1
        if nodata2 is not None:
            invalid |= b == nodata2
        if nodata3 is not None:
            invalid |= c == nodata3

        # Weighted mean:
        # 0–5 cm = 5 cm
        # 5–15 cm = 10 cm
        # 15–30 cm = 15 cm
        result = (a * 5 + b * 10 + c * 15) / 30.0

        result = result.astype(np.float32)
        result[invalid] = OUTPUT_NODATA

        profile = src1.profile.copy()
        profile.update(
            dtype=rasterio.float32,
            nodata=OUTPUT_NODATA,
            count=1,
            compress="lzw"
        )

        with rasterio.open(output_path, "w", **profile) as dst:
            dst.write(result, 1)

    valid = result[result != OUTPUT_NODATA]

    print("Done")
    print(f"Saved: {output_path}")
    print(f"Exists: {output_path.exists()}")

    if valid.size > 0:
        print("Stats:")
        print(f"  min:  {valid.min():.4f}")
        print(f"  max:  {valid.max():.4f}")
        print(f"  mean: {valid.mean():.4f}")


if __name__ == "__main__":
    main()