import rasterio
import numpy as np
from pathlib import Path


# =========================
# НАСТРОЙКИ
# =========================

INPUT_RASTER = r"raw/clim_bio/wc2.1_2.5m_bio_18.tif"
OUTPUT_RASTER = r"output/clim_bio/bio18_score.tif"

# Если WorldClim temperature хранится как °C * 10, поставь 10
# Например 270 = 27.0 °C
SCALE_FACTOR = 1

# BIO5: Max Temperature of Warmest Month
# Логика:
# <= 15  → 0
# 18–27  → 1
# >= 30  → 0
MIN_ZERO = 0
OPT_MIN = 25
OPT_MAX = 200
MAX_ZERO = 650


# =========================
# ФУНКЦИЯ НОРМАЛИЗАЦИИ
# =========================

def trapezoid_score(arr, min_zero, opt_min, opt_max, max_zero):
    """
    Возвращает score от 0 до 1.

    min_zero → opt_min: рост 0 → 1
    opt_min → opt_max: 1
    opt_max → max_zero: спад 1 → 0
    ниже min_zero и выше max_zero: 0
    """

    score = np.zeros_like(arr, dtype=np.float32)

    # Рост от 0 до 1
    rising = (arr > min_zero) & (arr < opt_min)
    score[rising] = (arr[rising] - min_zero) / (opt_min - min_zero)

    # Зона оптимума
    optimal = (arr >= opt_min) & (arr <= opt_max)
    score[optimal] = 1.0

    # Спад от 1 до 0
    falling = (arr > opt_max) & (arr < max_zero)
    score[falling] = (max_zero - arr[falling]) / (max_zero - opt_max)

    # На всякий случай ограничиваем 0–1
    score = np.clip(score, 0, 1)

    return score


# =========================
# ОБРАБОТКА РАСТРА
# =========================

def main():
    input_path = Path(INPUT_RASTER)
    output_path = Path(OUTPUT_RASTER)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(input_path) as src:
        data = src.read(1).astype(np.float32)
        profile = src.profile.copy()
        nodata = src.nodata

        # Маска NoData
        if nodata is not None:
            nodata_mask = data == nodata
        else:
            nodata_mask = np.zeros(data.shape, dtype=bool)

        # Перевод WorldClim temperature из °C * 10 в °C
        data = data / SCALE_FACTOR

        # Считаем score
        score = trapezoid_score(
            data,
            min_zero=MIN_ZERO,
            opt_min=OPT_MIN,
            opt_max=OPT_MAX,
            max_zero=MAX_ZERO
        )

        # Возвращаем NoData
        score[nodata_mask] = -9999

        profile.update(
            dtype=rasterio.float32,
            nodata=-9999,
            compress="lzw"
        )

        with rasterio.open(output_path, "w", **profile) as dst:
            dst.write(score.astype(np.float32), 1)

    print("Done")
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    main()