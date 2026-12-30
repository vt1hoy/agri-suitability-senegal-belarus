import rasterio
import numpy as np
from pathlib import Path


# ============================================================
# INPUTS: all rasters must be aligned to the same grid
# values: 0 = unsuitable, 1 = suitable
# ============================================================

CLIMATE_SCORE = r"results/climate_score3.tif"
SOIL_SCORE    = r"results/soil_score.tif"
CROP_SCORE    = r"results/landcover_score.tif"
SLOPE_SCORE   = r"results/dem_score.tif"

OUTPUT_INDEX = r"results/peanut_index.tif"

OUTPUT_NODATA = -9999.0


# ============================================================
# WEIGHTS
# ============================================================

WEIGHTS = {
    "climate": 0.45,
    "soil": 0.45,
    #"crop": 0.20,
    "slope": 0.10,
}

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

        # защита от случайных значений вне 0–1
        data = np.clip(data, 0, 1)

        return data, invalid, profile


def check_same_grid(profiles):
    base = profiles[0]

    for i, profile in enumerate(profiles[1:], start=2):
        if profile["width"] != base["width"] or profile["height"] != base["height"]:
            raise ValueError(f"Raster #{i} has different size")

        if profile["transform"] != base["transform"]:
            raise ValueError(f"Raster #{i} has different transform")

        if profile["crs"] != base["crs"]:
            raise ValueError(f"Raster #{i} has different CRS")

    print("Grid check: OK")


def main():
    output_path = Path(OUTPUT_INDEX)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    climate, climate_invalid, climate_profile = read_score(CLIMATE_SCORE)
    soil, soil_invalid, soil_profile = read_score(SOIL_SCORE)
    crop, crop_invalid, crop_profile = read_score(CROP_SCORE)
    slope, slope_invalid, slope_profile = read_score(SLOPE_SCORE)

    check_same_grid([
        climate_profile,
        soil_profile,
        crop_profile,
        slope_profile
    ])

    invalid = (
        climate_invalid |
        soil_invalid |
        crop_invalid |
        slope_invalid
    )

    # Limiting factor rule:
    # if any core component is 0, final index becomes 0
    # Limiting factor rule for agroecological suitability:
# if climate, soil or slope is 0, agro score becomes 0
    limiting_zero = (
        (climate <= ZERO_THRESHOLD) |
        (soil <= ZERO_THRESHOLD) |
        (slope <= ZERO_THRESHOLD)
    )

    # Agroecological suitability without land cover
    agro_score = (
        WEIGHTS["climate"] * climate +
        WEIGHTS["soil"]    * soil +
        WEIGHTS["slope"]   * slope
    ).astype(np.float32)

    agro_score = np.clip(agro_score, 0, 1)

    # apply limiting zero to agro score
    agro_score[limiting_zero] = 0.0

    # Landcover/crop score acts as multiplier
    # cropland keeps score, forest almost kills it, water/built-up kills it
    potato_index = agro_score * crop

    potato_index = np.clip(potato_index, 0, 1)

    # apply NoData
    potato_index[invalid] = OUTPUT_NODATA

    profile = climate_profile.copy()
    profile.update(
        dtype=rasterio.float32,
        nodata=OUTPUT_NODATA,
        count=1,
        compress="lzw"
    )

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(potato_index.astype(np.float32), 1)

    valid = potato_index[potato_index != OUTPUT_NODATA]

    print("Done")
    print(f"Saved: {output_path}")
    print(f"Exists: {output_path.exists()}")

    print("Potato Belt Index stats:")
    print(f"  min:  {valid.min():.4f}")
    print(f"  max:  {valid.max():.4f}")
    print(f"  mean: {valid.mean():.4f}")
    print(f"  zero pixels: {(valid == 0).sum()}")
    print(f"  valid pixels: {valid.size}")


if __name__ == "__main__":
    main()