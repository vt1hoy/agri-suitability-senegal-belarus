import rasterio
import numpy as np
from pathlib import Path


# ============================================================
# INPUT / OUTPUT
# ============================================================

INPUT_SOC = r"output/soil_4326_2/senegal_soc_0_30cm_weighted_mean.tif"
OUTPUT_SOC_SCORE = r"output/soil_4326_3/soc_score.tif"

OUTPUT_NODATA = -9999.0


# ============================================================
# SOC SETTINGS
# ============================================================

# SoilGrids SOC values are in dg/kg.
# Example: 320 = 32.0 g/kg

SOC_SCALE_FACTOR = 10.0

SOC_MIN_ZERO = 0.0
SOC_OPT_MIN = 5.0
SOC_OPT_MAX = 25.0

SOC_MODERATE_HIGH = 60.0
SOC_VERY_HIGH = 120.0

SOC_HIGH_SCORE = 0.80
SOC_FLOOR_SCORE = 0.50


def soc_score_function(soc_gkg):
    """
    SOC suitability for potato.

    <= 5 g/kg       -> 0
    15–60 g/kg      -> 1
    60–120 g/kg     -> declines 1.0 -> 0.70
    120–250 g/kg    -> declines 0.70 -> 0.35
    >= 250 g/kg     -> 0.35
    """

    score = np.zeros_like(soc_gkg, dtype=np.float32)

    # 5–15: rise from 0 to 1
    rising = (soc_gkg > SOC_MIN_ZERO) & (soc_gkg < SOC_OPT_MIN)
    score[rising] = (
        (soc_gkg[rising] - SOC_MIN_ZERO)
        / (SOC_OPT_MIN - SOC_MIN_ZERO)
    )

    # 15–60: optimum
    optimal = (soc_gkg >= SOC_OPT_MIN) & (soc_gkg <= SOC_OPT_MAX)
    score[optimal] = 1.0

    # 60–120: slight penalty
    high = (soc_gkg > SOC_OPT_MAX) & (soc_gkg <= SOC_MODERATE_HIGH)
    score[high] = 1.0 - (
        (soc_gkg[high] - SOC_OPT_MAX)
        / (SOC_MODERATE_HIGH - SOC_OPT_MAX)
    ) * (1.0 - SOC_HIGH_SCORE)

    # 120–250: stronger penalty
    very_high = (soc_gkg > SOC_MODERATE_HIGH) & (soc_gkg < SOC_VERY_HIGH)
    score[very_high] = SOC_HIGH_SCORE - (
        (soc_gkg[very_high] - SOC_MODERATE_HIGH)
        / (SOC_VERY_HIGH - SOC_MODERATE_HIGH)
    ) * (SOC_HIGH_SCORE - SOC_FLOOR_SCORE)

    # >= 250: floor, not zero
    extreme = soc_gkg >= SOC_VERY_HIGH
    score[extreme] = SOC_FLOOR_SCORE

    return np.clip(score, 0, 1).astype(np.float32)


def main():
    input_path = Path(INPUT_SOC)
    output_path = Path(OUTPUT_SOC_SCORE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(input_path) as src:
        raw = src.read(1).astype(np.float32)
        profile = src.profile.copy()
        nodata = src.nodata

        invalid = ~np.isfinite(raw)

        if nodata is not None:
            invalid |= raw == nodata

        # Convert SoilGrids SOC from dg/kg to g/kg
        soc_gkg = raw / SOC_SCALE_FACTOR

        soc_score = soc_score_function(soc_gkg)
        soc_score[invalid] = OUTPUT_NODATA

        profile.update(
            dtype=rasterio.float32,
            nodata=OUTPUT_NODATA,
            count=1,
            compress="lzw"
        )

        with rasterio.open(output_path, "w", **profile) as dst:
            dst.write(soc_score.astype(np.float32), 1)

    valid = soc_score[soc_score != OUTPUT_NODATA]
    valid_soc = soc_gkg[~invalid]

    print("Done")
    print(f"Saved: {output_path}")
    print(f"Exists: {output_path.exists()}")

    print("SOC real values:")
    print(f"  min:  {valid_soc.min():.2f} g/kg")
    print(f"  max:  {valid_soc.max():.2f} g/kg")
    print(f"  mean: {valid_soc.mean():.2f} g/kg")

    print("SOC score:")
    print(f"  min:  {valid.min():.4f}")
    print(f"  max:  {valid.max():.4f}")
    print(f"  mean: {valid.mean():.4f}")


if __name__ == "__main__":
    main()