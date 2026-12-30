import rasterio
import numpy as np
from pathlib import Path
from rasterio.windows import Window


INPUT_RASTER = r"output/croap/mosaic_32628.tif"
OUTPUT_RASTER = r"output/croap/landcover_score.tif"

LANDCOVER_SCORES = {
    10: 0.05,   # Tree cover
    20: 0.35,   # Shrubland
    30: 0.65,   # Grassland
    40: 1.00,   # Cropland
    50: 0.00,   # Built-up
    60: 0.25,   # Bare / sparse vegetation
    70: 0.00,   # Snow and ice
    80: 0.00,   # Permanent water bodies
    90: 0.00,   # Herbaceous wetland
    95: 0.00,   # Mangroves
    100: 0.05,  # Moss and lichen
}

OUTPUT_NODATA = -9999.0
BLOCK_SIZE = 1024


def reclassify_landcover(arr, nodata=None):
    """
    Converts ESA WorldCover classes into peanut landcover suitability score 0–1.
    """

    score = np.full(arr.shape, OUTPUT_NODATA, dtype=np.float32)

    arr_int = arr.astype(np.int16)

    if nodata is not None:
        valid_mask = arr != nodata
    else:
        # ESA WorldCover unknown / nodata often appears as 0
        valid_mask = arr_int != 0

    for class_value, class_score in LANDCOVER_SCORES.items():
        mask = (arr_int == class_value) & valid_mask
        score[mask] = np.float32(class_score)

    return score


def main():
    input_path = Path(INPUT_RASTER)
    output_path = Path(OUTPUT_RASTER)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # удалить старый aux.xml, если был
    aux_path = Path(str(output_path) + ".aux.xml")
    if aux_path.exists():
        aux_path.unlink()

    with rasterio.open(input_path) as src:
        nodata = src.nodata

        profile = {
            "driver": "GTiff",
            "height": src.height,
            "width": src.width,
            "count": 1,
            "dtype": "float32",
            "crs": src.crs,
            "transform": src.transform,
            "nodata": OUTPUT_NODATA,
            "compress": "lzw",
            "tiled": True,
            "blockxsize": 256,
            "blockysize": 256,
            "BIGTIFF": "IF_SAFER",
        }

        with rasterio.open(output_path, "w", **profile) as dst:
            for row_off in range(0, src.height, BLOCK_SIZE):
                for col_off in range(0, src.width, BLOCK_SIZE):
                    win_width = min(BLOCK_SIZE, src.width - col_off)
                    win_height = min(BLOCK_SIZE, src.height - row_off)

                    window = Window(col_off, row_off, win_width, win_height)

                    data = src.read(1, window=window)
                    score = reclassify_landcover(data, nodata=nodata)

                    dst.write(score, 1, window=window)

            # нормальные статистические теги для QGIS
            dst.update_tags(1, STATISTICS_MINIMUM="0")
            dst.update_tags(1, STATISTICS_MAXIMUM="1")

    # финальная проверка
    with rasterio.open(output_path) as check:
        arr = check.read(1, masked=False)

        valid = arr[(arr != OUTPUT_NODATA) & np.isfinite(arr)]

        print("Output dtype:", check.dtypes[0])
        print("Output nodata:", check.nodata)
        print("Valid min:", valid.min())
        print("Valid max:", valid.max())
        print("Unique valid values:", np.unique(valid))

    print("Done")
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    main()