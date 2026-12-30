from osgeo import gdal
from pathlib import Path

# Входной VRT
input_vrt = Path(r"output/croap/crop_mosaic_4326.vrt")

# Выходной GeoTIFF
output_tif = Path(r"output/croap/crop_mosaic_4326.tif")

gdal.UseExceptions()

# Открываем VRT
src = gdal.Open(str(input_vrt))
if src is None:
    raise RuntimeError(f"Cannot open input VRT: {input_vrt}")

# Создаем GeoTIFF в EPSG:4326
warp_options = gdal.WarpOptions(
    format="GTiff",
    dstSRS="EPSG:4326",
    resampleAlg="near",  # важно для land cover / categorical raster
    srcNodata=0,
    dstNodata=0,
    creationOptions=[
        "TILED=YES",
        "COMPRESS=DEFLATE",
        "PREDICTOR=2",
        "BIGTIFF=IF_SAFER",
        "NUM_THREADS=ALL_CPUS",
        "BLOCKXSIZE=512",
        "BLOCKYSIZE=512",
    ],
    multithread=True,
)

print("Converting VRT to GeoTIFF...")
gdal.Warp(
    destNameOrDestDS=str(output_tif),
    srcDSOrSrcDSTab=src,
    options=warp_options,
)

src = None

# Добавляем пирамиды, чтобы QGIS не умирал
print("Building overviews...")
ds = gdal.Open(str(output_tif), gdal.GA_Update)
ds.BuildOverviews("NEAREST", [2, 4, 8, 16, 32, 64])
ds = None

print(f"Done: {output_tif}")