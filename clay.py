import rasterio
import numpy as np
from pathlib import Path


# ============================================================
# INPUT / OUTPUT
# ============================================================

INPUT_CLAY = r"output/soil_4326_2/senegal_clay_0_30cm_weighted_mean.tif"
OUTPUT_CLAY_SCORE = r"output/soil_4326_3/clay_score.tif"

OUTPUT_NODATA = -9999.0


# ============================================================
# CLAY THRESHOLDS FOR POTATO
# ============================================================

# SoilGrids clay values are in g/kg.
# Example: 180 = 18.0 %

CLAY_SCALE_FACTOR = 10.0

CLAY_MIN_ZERO = 0.0
CLAY_OPT_MIN = 0.0
CLAY_OPT_MAX = 18.0
CLAY_MAX_ZERO = 40.0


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
    input_path = Path(INPUT_CLAY)
    output_path = Path(OUTPUT_CLAY_SCORE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(input_path) as src:
        raw = src.read(1).astype(np.float32)
        profile = src.profile.copy()
        nodata = src.nodata

        invalid = ~np.isfinite(raw)

        if nodata is not None:
            invalid |= raw == nodata

        # Convert SoilGrids clay from g/kg to %
        clay_pct = raw / CLAY_SCALE_FACTOR

        clay_score = trapezoid_score(
            clay_pct,
            min_zero=CLAY_MIN_ZERO,
            opt_min=CLAY_OPT_MIN,
            opt_max=CLAY_OPT_MAX,
            max_zero=CLAY_MAX_ZERO
        )

        clay_score[invalid] = OUTPUT_NODATA

        profile.update(
            dtype=rasterio.float32,
            nodata=OUTPUT_NODATA,
            count=1,
            compress="lzw"
        )

        with rasterio.open(output_path, "w", **profile) as dst:
            dst.write(clay_score.astype(np.float32), 1)

    valid = clay_score[clay_score != OUTPUT_NODATA]
    valid_clay = clay_pct[~invalid]

    print("Done")
    print(f"Saved: {output_path}")
    print(f"Exists: {output_path.exists()}")

    print("Clay real values:")
    print(f"  min:  {valid_clay.min():.2f} %")
    print(f"  max:  {valid_clay.max():.2f} %")
    print(f"  mean: {valid_clay.mean():.2f} %")

    print("Clay score:")
    print(f"  min:  {valid.min():.4f}")
    print(f"  max:  {valid.max():.4f}")
    print(f"  mean: {valid.mean():.4f}")


if __name__ == "__main__":
    main()