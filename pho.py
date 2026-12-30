import rasterio
import numpy as np
from pathlib import Path


# ============================================================
# INPUT / OUTPUT
# ============================================================

INPUT_PH = r"output/soil_4326_2/senegal_phh2o_0_30cm_weighted_mean.tif"
OUTPUT_PH_SCORE = r"output/soil_4326_3/ph_score.tif"

OUTPUT_NODATA = -9999.0


# ============================================================
# pH THRESHOLDS FOR POTATO
# ============================================================

# SoilGrids phh2o raw values are pH * 10.
# Example: 58 = pH 5.8

PH_SCALE_FACTOR = 10.0

PH_MIN_ZERO = 4.5
PH_OPT_MIN = 5.5
PH_OPT_MAX = 7.3
PH_MAX_ZERO = 8.5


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
    input_path = Path(INPUT_PH)
    output_path = Path(OUTPUT_PH_SCORE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(input_path) as src:
        raw = src.read(1).astype(np.float32)
        profile = src.profile.copy()
        nodata = src.nodata

        invalid = ~np.isfinite(raw)

        if nodata is not None:
            invalid |= raw == nodata

        # Convert SoilGrids phh2o to real pH
        ph = raw / PH_SCALE_FACTOR

        ph_score = trapezoid_score(
            ph,
            min_zero=PH_MIN_ZERO,
            opt_min=PH_OPT_MIN,
            opt_max=PH_OPT_MAX,
            max_zero=PH_MAX_ZERO
        )

        ph_score[invalid] = OUTPUT_NODATA

        profile.update(
            dtype=rasterio.float32,
            nodata=OUTPUT_NODATA,
            count=1,
            compress="lzw"
        )

        with rasterio.open(output_path, "w", **profile) as dst:
            dst.write(ph_score.astype(np.float32), 1)

    valid = ph_score[ph_score != OUTPUT_NODATA]
    valid_ph = ph[~invalid]

    print("Done")
    print(f"Saved: {output_path}")
    print(f"Exists: {output_path.exists()}")

    print("pH real values:")
    print(f"  min:  {valid_ph.min():.2f}")
    print(f"  max:  {valid_ph.max():.2f}")
    print(f"  mean: {valid_ph.mean():.2f}")

    print("pH score:")
    print(f"  min:  {valid.min():.4f}")
    print(f"  max:  {valid.max():.4f}")
    print(f"  mean: {valid.mean():.4f}")


if __name__ == "__main__":
    main()