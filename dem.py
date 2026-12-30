import rasterio
import numpy as np
from pathlib import Path
from rasterio.windows import Window


# ============================================================
# PATHS
# ============================================================

INPUT_DEM = r"raw/dem/dem_32628.tif"

OUTPUT_SLOPE_DEGREES = r"output/dem/slope_degrees.tif"
OUTPUT_SLOPE_SCORE = r"output/dem/slope_score.tif"


# ============================================================
# SETTINGS
# ============================================================

OUTPUT_NODATA = -9999.0
BLOCK_SIZE = 1024

# Slope thresholds in degrees
OPT_MAX = 3.0        # 0–3° = 1
MID_MAX = 7.0        # 3–7° = 1 → 0.5
MAX_ZERO = 10.0      # 7–10° = 0.5 → 0


# ============================================================
# FUNCTIONS
# ============================================================

def calculate_slope_degrees(dem_array, xres, yres):
    """
    Calculates slope in degrees from DEM.
    DEM must be in projected CRS with horizontal units in meters.
    """

    dz_dy, dz_dx = np.gradient(dem_array, yres, xres)

    slope_rad = np.arctan(np.sqrt(dz_dx ** 2 + dz_dy ** 2))
    slope_deg = np.degrees(slope_rad)

    return slope_deg.astype(np.float32)


def slope_to_score(slope):
    """
    Converts slope degrees to suitability score 0–1.

    0–3°   -> 1.0
    3–7°   -> linear decline 1.0 to 0.5
    7–10°  -> linear decline 0.5 to 0.0
    >10°   -> 0.0
    """

    score = np.zeros_like(slope, dtype=np.float32)

    # 0–3 degrees = perfect
    optimal = (slope >= 0) & (slope <= OPT_MAX)
    score[optimal] = 1.0

    # 3–7 degrees: 1 -> 0.5
    moderate = (slope > OPT_MAX) & (slope <= MID_MAX)
    score[moderate] = 1.0 - ((slope[moderate] - OPT_MAX) / (MID_MAX - OPT_MAX)) * 0.5

    # 7–10 degrees: 0.5 -> 0
    steep = (slope > MID_MAX) & (slope <= MAX_ZERO)
    score[steep] = 0.5 - ((slope[steep] - MID_MAX) / (MAX_ZERO - MID_MAX)) * 0.5

    # >10 stays 0
    score = np.clip(score, 0, 1)

    return score.astype(np.float32)


def main():
    input_path = Path(INPUT_DEM)
    slope_path = Path(OUTPUT_SLOPE_DEGREES)
    score_path = Path(OUTPUT_SLOPE_SCORE)

    slope_path.parent.mkdir(parents=True, exist_ok=True)
    score_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(input_path) as src:
        if src.crs is None:
            raise ValueError("DEM has no CRS. Reproject DEM to a metric CRS first.")

        if src.crs.is_geographic:
            raise ValueError(
                "DEM is in geographic CRS, probably EPSG:4326. "
                "Reproject it to a metric CRS first, for Belarus use EPSG:32635."
            )

        profile = src.profile.copy()
        nodata = src.nodata

        xres = abs(src.transform.a)
        yres = abs(src.transform.e)

        print("DEM CRS:", src.crs)
        print("Pixel size:", xres, yres)

        out_profile = profile.copy()
        out_profile.update(
            dtype=rasterio.float32,
            nodata=OUTPUT_NODATA,
            count=1,
            compress="lzw",
            tiled=True,
            blockxsize=256,
            blockysize=256
        )

        width = src.width
        height = src.height

        valid_count = 0
        score_sum = 0.0
        score_min = np.inf
        score_max = -np.inf

        with rasterio.open(slope_path, "w", **out_profile) as slope_dst, \
             rasterio.open(score_path, "w", **out_profile) as score_dst:

            for row_off in range(0, height, BLOCK_SIZE):
                for col_off in range(0, width, BLOCK_SIZE):
                    win_width = min(BLOCK_SIZE, width - col_off)
                    win_height = min(BLOCK_SIZE, height - row_off)

                    core_window = Window(col_off, row_off, win_width, win_height)

                    # +1 pixel border around block for gradient calculation
                    padded_window = Window(
                        col_off - 1,
                        row_off - 1,
                        win_width + 2,
                        win_height + 2
                    )

                    dem_ma = src.read(
                        1,
                        window=padded_window,
                        boundless=True,
                        masked=True
                    )

                    dem = dem_ma.astype(np.float32).filled(np.nan)

                    # Calculate slope on padded block
                    slope_padded = calculate_slope_degrees(dem, xres, yres)

                    # Crop back to original block
                    slope_core = slope_padded[1:-1, 1:-1]

                    # Core nodata mask
                    mask_padded = np.ma.getmaskarray(dem_ma)
                    mask_core = mask_padded[1:-1, 1:-1]

                    invalid = mask_core | ~np.isfinite(slope_core)

                    slope_core[invalid] = OUTPUT_NODATA

                    score_core = slope_to_score(slope_core)
                    score_core[invalid] = OUTPUT_NODATA

                    slope_dst.write(slope_core.astype(np.float32), 1, window=core_window)
                    score_dst.write(score_core.astype(np.float32), 1, window=core_window)

                    valid = score_core != OUTPUT_NODATA
                    if np.any(valid):
                        vals = score_core[valid]
                        valid_count += vals.size
                        score_sum += float(vals.sum())
                        score_min = min(score_min, float(vals.min()))
                        score_max = max(score_max, float(vals.max()))

        print("Done")
        print(f"Slope degrees saved: {slope_path}")
        print(f"Slope score saved:   {score_path}")
        print(f"Exists slope: {slope_path.exists()}")
        print(f"Exists score: {score_path.exists()}")

        if valid_count > 0:
            print("Score stats:")
            print(f"  min:  {score_min:.4f}")
            print(f"  max:  {score_max:.4f}")
            print(f"  mean: {score_sum / valid_count:.4f}")
            print(f"  valid pixels: {valid_count}")


if __name__ == "__main__":
    main()