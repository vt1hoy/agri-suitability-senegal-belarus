import requests
from pathlib import Path
import rasterio


# ============================================================
# OUTPUT
# ============================================================

OUTPUT_DIR = Path(r"output/soil_4326")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# BELARUS BBOX IN EPSG:4326
# ============================================================

LON_MIN = -18.5
LAT_MIN = 12.0
LON_MAX = -11.0
LAT_MAX = 17.2

# ============================================================
# LAYERS
# ============================================================

PROPERTIES = ["sand", "clay", "phh2o", "soc"]
DEPTHS = ["0-5cm", "5-15cm", "15-30cm"]
STAT = "mean"


# ============================================================
# WCS SETTINGS
# ============================================================

# В градусах. 0.0025° примерно 250–280 м по широте.
# Нам хватит, потом всё равно приводим к ref.tif.
RESX = 0.0025
RESY = 0.0025

CRS = "EPSG:4326"
FORMAT = "GEOTIFF_INT16"


def looks_like_geotiff(content: bytes) -> bool:
    return content[:4] in [b"II*\x00", b"MM\x00*"]


def check_raster(path: Path):
    with rasterio.open(path) as src:
        print("  CRS:", src.crs)
        print("  Bounds:", src.bounds)
        print("  Size:", src.width, "x", src.height)
        print("  Nodata:", src.nodata)


def download_layer(property_name: str, depth: str, stat: str):
    coverage_id = f"{property_name}_{depth}_{stat}"
    output_file = OUTPUT_DIR / f"belarus_{coverage_id}_4326.tif"

    url = "https://maps.isric.org/mapserv"

    params = {
        "map": f"/map/{property_name}.map",
        "SERVICE": "WCS",
        "VERSION": "1.0.0",
        "REQUEST": "GetCoverage",
        "COVERAGE": coverage_id,
        "CRS": CRS,
        "BBOX": f"{LON_MIN},{LAT_MIN},{LON_MAX},{LAT_MAX}",
        "RESX": str(RESX),
        "RESY": str(RESY),
        "FORMAT": FORMAT,
    }

    print("=" * 80)
    print("Downloading:", coverage_id)
    print("Output:", output_file)

    response = requests.get(url, params=params, timeout=300)

    print("HTTP:", response.status_code)
    print("URL:", response.url)

    if response.status_code != 200:
        print(response.text[:3000])
        raise RuntimeError(f"HTTP error for {coverage_id}")

    content = response.content

    if not looks_like_geotiff(content):
        print("Server returned not a GeoTIFF. First 3000 chars:")
        print(content[:3000].decode("utf-8", errors="replace"))
        raise RuntimeError(f"Not a GeoTIFF for {coverage_id}")

    with open(output_file, "wb") as f:
        f.write(content)

    print(f"Saved: {output_file}")
    print(f"Size: {output_file.stat().st_size / 1024 / 1024:.2f} MB")

    check_raster(output_file)


def main():
    for property_name in PROPERTIES:
        for depth in DEPTHS:
            download_layer(property_name, depth, STAT)

    print("=" * 80)
    print("All SoilGrids layers downloaded in EPSG:4326.")


if __name__ == "__main__":
    main()