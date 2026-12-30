from pathlib import Path
import subprocess

INPUT_VRT = Path(r"output/croap/crop_mosaic_4326.vrt")
OUTPUT_TIF = Path(r"output/croap/mosaic_32628.tif")

cmd = [
    "gdalwarp",
    "-overwrite",

    # source and target CRS
    "-s_srs", "EPSG:4326",
    "-t_srs", "EPSG:32628",

    # resampling
    "-r", "near",

    # compression / performance
    "-of", "GTiff",
    "-co", "COMPRESS=LZW",
    "-co", "TILED=YES",
    "-co", "BIGTIFF=YES",

    # multithreading
    "-multi",
    "-wo", "NUM_THREADS=ALL_CPUS",

    str(INPUT_VRT),
    str(OUTPUT_TIF)
]

print("Running:")
print(" ".join(cmd))

subprocess.run(cmd, check=True)

print(f"Done: {OUTPUT_TIF}")