import rasterio
import numpy as np
from pathlib import Path


# ============================================================
# INPUT / OUTPUT
# ============================================================

INPUT_SAND = r"output/soil_4326_2/senegal_sand_0_30cm_weighted_mean.tif"
OUTPUT_SAND_SCORE = r"output/soil_4326_3/sand_score.tif"

OUTPUT_NODATA = -9999.0


# ============================================================
# SAND THRESHOLDS FOR POTATO
# ============================================================

# SoilGrids sand values are in g/kg.
# Example: 560 = 56.0 %

SAND_SCALE_FACTOR = 10.0

SAND_MIN_ZERO = 20.0
SAND_OPT_MIN = 50.0
SAND_OPT_MAX = 85.0
SAND_MAX_ZERO = 100.0


# ============================================================
# FUZZY FUNCTION
# ============================================================

def trapezoid_score(arr, min_zero, opt_min, opt_max, max_zero):
    """
    min_zero -> opt_min: score rises from 0 to 1
    opt_min -> opt_max: score = 1
    opt_max -> max_zero: score falls from 1 to 0

    below min_zero = 0
    above max_zero = 0
    """

    score = np.zeros_like(arr, dtype=np.float32)

    rising = (arr > min_zero) & (arr < opt_min)
    score[rising] = (arr[rising] - min_zero) / (opt_min - min_zero)

    optimal = (arr >= opt_min) & (arr <= opt_max)
    score[optimal] = 1.0

    falling = (arr > opt_max) & (arr < max_zero)
    score[falling] = (max_zero - arr[falling]) / (max_zero - opt_max)

    return np.clip(score, 0, 1).astype(np.float32)


def main():
    input_path = Path(INPUT_SAND)
    output_path = Path(OUTPUT_SAND_SCORE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(input_path) as src:
        raw = src.read(1).astype(np.float32)
        profile = src.profile.copy()
        nodata = src.nodata

        invalid = ~np.isfinite(raw)

        if nodata is not None:
            invalid |= raw == nodata

        # Convert SoilGrids sand from g/kg to %
        sand_pct = raw / SAND_SCALE_FACTOR

        sand_score = trapezoid_score(
            sand_pct,
            min_zero=SAND_MIN_ZERO,
            opt_min=SAND_OPT_MIN,
            opt_max=SAND_OPT_MAX,
            max_zero=SAND_MAX_ZERO
        )

        sand_score[invalid] = OUTPUT_NODATA

        profile.update(
            dtype=rasterio.float32,
            nodata=OUTPUT_NODATA,
            count=1,
            compress="lzw"
        )

        with rasterio.open(output_path, "w", **profile) as dst:
            dst.write(sand_score.astype(np.float32), 1)

    valid = sand_score[sand_score != OUTPUT_NODATA]
    valid_sand = sand_pct[~invalid]

    print("Done")
    print(f"Saved: {output_path}")
    print(f"Exists: {output_path.exists()}")

    print("Sand real values:")
    print(f"  min:  {valid_sand.min():.2f} %")
    print(f"  max:  {valid_sand.max():.2f} %")
    print(f"  mean: {valid_sand.mean():.2f} %")

    print("Sand score:")
    print(f"  min:  {valid.min():.4f}")
    print(f"  max:  {valid.max():.4f}")
    print(f"  mean: {valid.mean():.4f}")


if __name__ == "__main__":
    main()