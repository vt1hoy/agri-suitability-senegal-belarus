from osgeo import gdal, osr
import os

xmin = 226214.448842
ymin = 1362016.521325
xmax = 897103.441684
ymax = 1845494.169133

width = xmax - xmin
height = ymax - ymin

cols_target = 15000
rows_target = 15000

pixel_size = max(width / cols_target, height / rows_target)

cols = int(width / pixel_size)
rows = int(height / pixel_size)

print(f"Pixel size: {pixel_size:.2f} m")
print(f"Raster: {cols} x {rows}")

out_path = r"output/ref.tif"

# 👉 создаём папку
os.makedirs(os.path.dirname(out_path), exist_ok=True)

driver = gdal.GetDriverByName("GTiff")

ds = driver.Create(
    out_path,
    cols,
    rows,
    1,
    gdal.GDT_Float32,
    options=["COMPRESS=LZW"]
)

if ds is None:
    raise RuntimeError("GDAL не смог создать raster")

gt = (
    xmin,
    pixel_size,
    0,
    ymax,
    0,
    -pixel_size
)

ds.SetGeoTransform(gt)

srs = osr.SpatialReference()
srs.ImportFromEPSG(32628)
ds.SetProjection(srs.ExportToWkt())

band = ds.GetRasterBand(1)
band.Fill(0)
band.SetNoDataValue(-9999)

ds.FlushCache()
ds = None

print("DONE → ref_15k.tif")