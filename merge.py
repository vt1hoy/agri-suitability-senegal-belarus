from pathlib import Path
import subprocess

INPUT_DIR = Path(r"input_tifs")
OUTPUT_DIR = Path(r"output/croap")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

vrt_path = OUTPUT_DIR / "crop_mosaic_4326.vrt"
tif_list_path = OUTPUT_DIR / "tif_list.txt"

tifs = sorted(INPUT_DIR.glob("*.tif")) + sorted(INPUT_DIR.glob("*.tiff"))

if not tifs:
    raise FileNotFoundError(f"No .tif files found in {INPUT_DIR}")

with open(tif_list_path, "w", encoding="utf-8") as f:
    for tif in tifs:
        f.write(str(tif) + "\n")

cmd = [
    "gdalbuildvrt",
    "-overwrite",
    "-input_file_list", str(tif_list_path),
    str(vrt_path)
]

print("Running:")
print(" ".join(cmd))

subprocess.run(cmd, check=True)

print(f"Done: {vrt_path}")
print(f"Files used: {len(tifs)}")