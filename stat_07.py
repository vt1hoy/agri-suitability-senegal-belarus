import rasterio
import geopandas as gpd
import numpy as np
import pandas as pd
from pathlib import Path
from rasterio.features import geometry_mask


# ============================================================
# INPUTS
# ============================================================

RASTER_PATH = r"results/peanut_index_mask.tif"

REGIONS_VECTOR = r"boarders.geojson"
REGION_NAME_FIELD = "NAME_1"   # поменяй на своё поле: NAME, oblast, region и т.д.

OUTPUT_CSV = r"results/peanut_suitability_by_region.csv"
OUTPUT_GPKG = r"results/peanut_suitability_by_region.geojson"

THRESHOLD = 0.7
OUTPUT_NODATA = -9999.0

# Если True, пиксель считается внутри полигона даже если только касается границы.
# Для регионального масштаба можно оставить False.
ALL_TOUCHED = False


# ============================================================
# MAIN
# ============================================================

def main():
    raster_path = Path(RASTER_PATH)
    vector_path = Path(REGIONS_VECTOR)

    with rasterio.open(raster_path) as src:
        raster = src.read(1).astype(np.float32)
        raster_crs = src.crs
        transform = src.transform
        nodata = src.nodata

        if raster_crs is None:
            raise ValueError("Raster has no CRS.")

        if raster_crs.is_geographic:
            raise ValueError(
                "Raster is in geographic CRS. Reproject to metric CRS first, "
                "otherwise area calculation will be wrong."
            )

        pixel_area_m2 = abs(transform.a * transform.e)
        pixel_area_km2 = pixel_area_m2 / 1_000_000

        print("Raster CRS:", raster_crs)
        print("Pixel area, m2:", pixel_area_m2)
        print("Pixel area, km2:", pixel_area_km2)

        invalid = ~np.isfinite(raster)

        if nodata is not None:
            invalid |= raster == nodata
        else:
            invalid |= raster == OUTPUT_NODATA

        regions = gpd.read_file(vector_path)

        if regions.crs is None:
            raise ValueError("Vector has no CRS.")

        if regions.crs != raster_crs:
            regions = regions.to_crs(raster_crs)

        results = []

        for idx, row in regions.iterrows():
            geom = row.geometry

            if geom is None or geom.is_empty:
                continue

            region_name = row[REGION_NAME_FIELD]

            # Mask: True outside polygon, False inside polygon
            outside_mask = geometry_mask(
                [geom],
                out_shape=raster.shape,
                transform=transform,
                invert=False,
                all_touched=ALL_TOUCHED
            )

            inside_mask = ~outside_mask

            valid_inside = inside_mask & ~invalid

            high_suitability = valid_inside & (raster >= THRESHOLD)

            valid_pixels = int(valid_inside.sum())
            high_pixels = int(high_suitability.sum())

            high_area_km2 = high_pixels * pixel_area_km2
            valid_raster_area_km2 = valid_pixels * pixel_area_km2

            region_area_km2 = geom.area / 1_000_000

            pct_of_region = (
                high_area_km2 / region_area_km2 * 100
                if region_area_km2 > 0 else 0
            )

            pct_of_valid_raster = (
                high_area_km2 / valid_raster_area_km2 * 100
                if valid_raster_area_km2 > 0 else 0
            )

            mean_index = float(np.nanmean(raster[valid_inside])) if valid_pixels > 0 else np.nan

            results.append({
                REGION_NAME_FIELD: region_name,
                "region_area_km2": region_area_km2,
                "valid_raster_area_km2": valid_raster_area_km2,
                "high_suit_area_km2": high_area_km2,
                "high_suit_pct_region": pct_of_region,
                "high_suit_pct_valid": pct_of_valid_raster,
                "mean_potato_index": mean_index,
                "threshold": THRESHOLD,
            })

            print(
                f"{region_name}: "
                f"{high_area_km2:.1f} km2 >= {THRESHOLD}, "
                f"{pct_of_region:.2f}% of region"
            )

    df = pd.DataFrame(results)
    df = df.sort_values("high_suit_pct_region", ascending=False)

    Path(OUTPUT_CSV).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")

    # Join results back to vector for QGIS visualization
    regions_out = regions.merge(df, on=REGION_NAME_FIELD, how="left")
    regions_out.to_file(OUTPUT_GPKG, layer="potato_suitability_by_region", driver="GPKG")

    print("")
    print("Done")
    print(f"CSV saved:  {OUTPUT_CSV}")
    print(f"GPKG saved: {OUTPUT_GPKG}")

    print("")
    print(df)


if __name__ == "__main__":
    main()