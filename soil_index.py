import rasterio
import numpy as np
from pathlib import Path


# ============================================================
# INPUTS: score rasters 0–1
# ============================================================

SAND_SCORE = r"output/soil_4326_3/sand_score.tif"
CLAY_SCORE = r"output/soil_4326_3/clay_score.tif"
PH_SCORE   = r"output/soil_4326_3/ph_score.tif"
SOC_SCORE  = r"output/soil_4326_3/soc_score.tif"

OUTPUT_SOIL_SCORE = r"output/soil_4326_3/soil_score.tif"

OUTPUT_NODATA = -9999.0

# Всё, что <= этому значению, считаем лимитирующим нулём
ZERO_THRESHOLD = 0.0


# ============================================================
# FUNCTIONS
# ============================================================

def read_score(path):
    with rasterio.open(path) as src:
        data = src.read(1).astype(np.float32)
        profile = src.profile.copy()
        nodata = src.nodata

        invalid = ~np.isfinite(data)

        if nodata is not None:
            invalid |= data == nodata

        data = np.clip(data, 0, 1)

        return data, invalid, profile


def check_same_grid(profiles):
    base = profiles[0]

    for profile in profiles[1:]:
        if profile["width"] != base["width"] or profile["height"] != base["height"]:
            raise ValueError("Different raster size")

        if profile["transform"] != base["transform"]:
            raise ValueError("Different raster transform")

        if profile["crs"] != base["crs"]:
            raise ValueError("Different CRS")

    print("Grid check: OK")


def main():
    output_path = Path(OUTPUT_SOIL_SCORE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    sand, sand_invalid, sand_profile = read_score(SAND_SCORE)
    clay, clay_invalid, clay_profile = read_score(CLAY_SCORE)
    ph, ph_invalid, ph_profile = read_score(PH_SCORE)
    soc, soc_invalid, soc_profile = read_score(SOC_SCORE)

    check_same_grid([sand_profile, clay_profile, ph_profile, soc_profile])

    invalid = sand_invalid | clay_invalid | ph_invalid | soc_invalid

    # Лимитирующий фактор:
    # texture и pH могут убить почвенную пригодность,
    # SOC не убивает, а только снижает итоговый score.
    limiting_zero = (
        (sand <= ZERO_THRESHOLD) |
        (clay <= ZERO_THRESHOLD) |
        (ph <= ZERO_THRESHOLD)
    )

    soil_score = (
        0.35 * sand +
        0.30 * clay +
        0.25 * ph +
        0.10 * soc
    ).astype(np.float32)

    soil_score = np.clip(soil_score, 0, 1)

    # Применяем лимитирующий ноль
    soil_score[limiting_zero] = 0.0

    # Возвращаем NoData
    soil_score[invalid] = OUTPUT_NODATA

    profile = sand_profile.copy()
    profile.update(
        dtype=rasterio.float32,
        nodata=OUTPUT_NODATA,
        count=1,
        compress="lzw"
    )

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(soil_score.astype(np.float32), 1)

    valid = soil_score[soil_score != OUTPUT_NODATA]

    print("Done")
    print(f"Saved: {output_path}")
    print(f"Exists: {output_path.exists()}")

    print("Soil score stats:")
    print(f"  min:  {valid.min():.4f}")
    print(f"  max:  {valid.max():.4f}")
    print(f"  mean: {valid.mean():.4f}")
    print(f"  zero pixels: {(valid == 0).sum()}")
    print(f"  valid pixels: {valid.size}")


if __name__ == "__main__":
    main()