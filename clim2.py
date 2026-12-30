import rasterio
import numpy as np
from pathlib import Path


# ============================================================
# INPUT RASTERS: уже нормализованные score 0–1
# ============================================================

BIO5_SCORE = r"output/clim_bio/bio5_score.tif"
BIO10_SCORE = r"output/clim_bio/bio10_score.tif"
BIO12_SCORE = r"output/clim_bio/bio12_score.tif"
BIO18_SCORE = r"output/clim_bio/bio18_score.tif"

OUTPUT_RASTER = r"output/clim_bio/climate_score3.tif"


# ============================================================
# WEIGHTS
# ============================================================

WEIGHTS = {
    "bio10": 0.35,  # основной температурный фон
    "bio5":  0.20,  # перегрев / heat stress
    "bio12": 0.40,  # главный водный слой
    "bio18": 0.05,  # слабая сезонная поправка, НЕ фильтр
}


# ============================================================
# SETTINGS
# ============================================================

OUTPUT_NODATA = -9999.0

# Всё, что <= ZERO_THRESHOLD, считается лимитирующим нулём
ZERO_THRESHOLD = 0.0

# Если True, дополнительно растянет итоговый raster по min-max.
# Для аналитики лучше False, потому что твои входы уже 0–1.
DO_MINMAX_NORMALIZE = False


# ============================================================
# FUNCTIONS
# ============================================================

def read_score_raster(path):
    with rasterio.open(path) as src:
        data = src.read(1).astype(np.float32)
        profile = src.profile.copy()
        nodata = src.nodata

        if nodata is not None:
            nodata_mask = data == nodata
        else:
            nodata_mask = np.zeros(data.shape, dtype=bool)

        invalid_mask = nodata_mask | ~np.isfinite(data)

        return data, invalid_mask, profile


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


def minmax_normalize(arr, valid_mask):
    result = arr.copy()

    valid_values = result[valid_mask]

    if valid_values.size == 0:
        raise ValueError("No valid pixels for min-max normalization")

    min_val = np.nanmin(valid_values)
    max_val = np.nanmax(valid_values)

    if max_val == min_val:
        print("Warning: min == max, skipping min-max normalization")
        return result

    result[valid_mask] = (result[valid_mask] - min_val) / (max_val - min_val)

    return result


# ============================================================
# MAIN
# ============================================================

def main():
    output_path = Path(OUTPUT_RASTER)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    bio5, bio5_invalid, profile5 = read_score_raster(BIO5_SCORE)
    bio10, bio10_invalid, profile10 = read_score_raster(BIO10_SCORE)
    bio12, bio12_invalid, profile12 = read_score_raster(BIO12_SCORE)
    bio18, bio18_invalid, profile18 = read_score_raster(BIO18_SCORE)

    check_same_grid([profile5, profile10, profile12, profile18])

    # Общая NoData / invalid маска
    invalid_mask = (
        bio5_invalid |
        bio10_invalid |
        bio12_invalid |
        bio18_invalid
    )

    # Защита от значений вне 0–1
    bio5 = np.clip(bio5, 0, 1)
    bio10 = np.clip(bio10, 0, 1)
    bio12 = np.clip(bio12, 0, 1)
    bio18 = np.clip(bio18, 0, 1)

    # Лимитирующий фактор:
    # если хотя бы один слой = 0, итоговый climate_score = 0
    limiting_zero_mask = (
        (bio5 <= ZERO_THRESHOLD) |
        (bio10 <= ZERO_THRESHOLD) |
        (bio12 <= ZERO_THRESHOLD) |
        (bio18 <= ZERO_THRESHOLD)
    )

    # Взвешенный индекс
    climate_score = (
        WEIGHTS["bio10"] * bio10 +
        WEIGHTS["bio18"] * bio18 +
        WEIGHTS["bio5"]  * bio5 +
        WEIGHTS["bio12"] * bio12
    ).astype(np.float32)

    # Применяем лимитирующий ноль
    climate_score[limiting_zero_mask] = 0.0

    # Возвращаем NoData
    climate_score[invalid_mask] = OUTPUT_NODATA

    # Финальная защита 0–1
    valid_mask = ~invalid_mask

    climate_score[valid_mask] = np.clip(climate_score[valid_mask], 0, 1)

    # Опциональная min-max нормализация
    if DO_MINMAX_NORMALIZE:
        nonzero_valid_mask = valid_mask & (climate_score != OUTPUT_NODATA)
        climate_score = minmax_normalize(climate_score, nonzero_valid_mask)
        climate_score[invalid_mask] = OUTPUT_NODATA

    # Профиль выхода
    out_profile = profile5.copy()
    out_profile.update(
        dtype=rasterio.float32,
        nodata=OUTPUT_NODATA,
        count=1,
        compress="lzw"
    )

    with rasterio.open(output_path, "w", **out_profile) as dst:
        dst.write(climate_score.astype(np.float32), 1)

    print("Done")
    print(f"Saved: {output_path}")
    print(f"Exists: {output_path.exists()}")

    valid_values = climate_score[climate_score != OUTPUT_NODATA]

    print("Stats:")
    print(f"  min:  {valid_values.min():.4f}")
    print(f"  max:  {valid_values.max():.4f}")
    print(f"  mean: {valid_values.mean():.4f}")
    print(f"  zero pixels: {(valid_values == 0).sum()}")
    print(f"  valid pixels: {valid_values.size}")


if __name__ == "__main__":
    main()