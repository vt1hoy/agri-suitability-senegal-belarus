# AgriSuitability | Senegal Peanut & Belarus Potato

**BIOGEO · Crop suitability · Agroecological GIS analysis**

A multi-criteria GIS case study of potential crop suitability based on open climate, soil, terrain and land-cover data. The published portfolio contains two applications: peanut cultivation in Senegal and potato cultivation in Belarus.

[Full BIOGEO case study](https://biogeosite-next.vercel.app/suitability-index) · [Senegal map (PDF)](https://biogeosite-next.vercel.app/assets/suitability-index/pdf/peanut_suitability.pdf) · [Belarus map (PDF)](https://biogeosite-next.vercel.app/assets/suitability-index/pdf/potato_suitability.pdf)

## Senegal | Peanut suitability

![Senegal peanut suitability — BIOGEO](peanut_suitability.webp)

## Belarus | Potato suitability

![Belarus potato suitability — BIOGEO](potato_suitability.webp)

## Published findings

| Indicator | Senegal — peanut | Belarus — potato |
| --- | ---: | ---: |
| High-suitability threshold | ≥0.70 | ≥0.70 |
| High-suitability area | 28,900 km² | 60,200 km² |
| Share of national territory | 14.7% | 29.1% |
| Largest mapped high-suitability area | Kaffrine (~5,900 km²) | Minsk Region (~12,900 km²) |

These figures were published on the portfolio website; they have not been independently recalculated for this repository. The models are crop-specific; scores are relative suitability indicators, not interchangeable yield estimates.

## Method: Senegal peanut

The original workflow reclassifies environmental variables to suitability scores (0–1) using crop-specific response functions. It combines WorldClim BIO5, BIO10, BIO12 and BIO18; SoilGrids pH, sand, clay and organic carbon for the 0–30 cm soil profile; land-cover scores from ESA WorldCover; and derived terrain slope.

| Component | Sub-indicators / weight |
| --- | --- |
| Climate | BIO10 35%, BIO5 20%, BIO12 40%, BIO18 5% |
| Soil | Sand 35%, clay 30%, pH 25%, SOC 10% |
| Agroecological score | Climate 45%, soil 45%, slope 10% |
| Land cover | Separate multiplier, not an additive component |

The 0–30 cm soil values are thickness-weighted from 0–5, 5–15 and 15–30 cm layers. Zero-score limiting factors are enforced in the original implementation. The recovered climate script includes a zero limit for BIO18 as well, despite its comment describing a weak seasonal adjustment. The recovered final index computes the agroecological score and multiplies it by the land-cover suitability score. Pixel scores ≥0.70 are used in regional area calculations.

### Source datasets

- [WorldClim 2.1](https://worldclim.org/) — bioclimatic variables.
- [ISRIC SoilGrids](https://soilgrids.org/) — soil texture, pH and soil organic carbon.
- [ESA WorldCover](https://esa-worldcover.org/) — 2021 land-cover classes.
- [OpenTopography](https://opentopography.org/) — DEM source cited by the portfolio.
- Administrative polygons for regional statistics (exact source edition not included).

## Source scripts

The 19 recovered Python files relate to the Senegal project. The Belarus map is included as a published comparative portfolio artifact; its separate implementation has not been recovered.

| Stage | Files |
| --- | --- |
| Reference grid and alignment | ref.py, ref2.py |
| Climate | clim.py, clim2.py |
| Soil inputs and depth aggregation | soil.py, soil2.py |
| Soil response functions | pho.py, sand.py, clay.py, soc.py, soil_index.py |
| Land cover mosaicking and scoring | merge.py, vrt_to_tif.py, reproject.py, crop.py |
| Terrain slope | dem.py |
| Composite index | index_2.py |
| Regional area and checks | stat_07.py, test1.py |

The scripts were adapted from the author's original files with local Windows project paths changed to relative paths. Model parameters and numerical logic remain unchanged.

## Environment and inputs

A conda-forge environment is provided for Python, GDAL (including CLI tools), Rasterio, GeoPandas, NumPy, pandas and requests.

```bash
conda env create -f environment.yml
conda activate biogeo-agrisuitability
```

The original workflow is not a one-command pipeline. It was run in stages, with individual variables selected in configuration constants, rasters aligned to a common reference grid, and the final raster masked for statistics.

The raw input rasters, exact data snapshots, regional polygons and intermediate products are not bundled. In particular:
- clim.py is currently configured for BIO18; the other BIO raster scores are required by clim2.py.
- soil2.py currently aggregates pH; the remaining soil variables require analogous input preparation.
- Soil download filenames retain an earlier **belarus** prefix although the configured geographic extent is Senegal. The final index script retains a variable named **potato_index** but writes the Senegal peanut result. These are legacy naming details in the original scripts, not separate Belarus code.
- Alignment to the same grid is required for the component rasters; the recovered ref2.py is configured for the soil score. The region-statistics script expects the masked output.

All 19 source files were syntax-checked, but the original full numerical workflow has not been rerun. Results depend on input versions, crop thresholds, resampling, masking and the chosen weights.

## Limitations

This is a screening-level spatial suitability proxy, not a crop-yield model or field validation. Irrigation, variety, management, pests, access to inputs, seasonal weather variability and local ground conditions are not directly measured. High mapped scores indicate areas for further agronomic and field investigation rather than guaranteed productivity.

## Résumé en français

AgriSuitability est une étude SIG multicritère qui évalue le potentiel agroécologique de territoires à partir de données ouvertes sur le climat, les sols, le relief et l'occupation du sol. Le portfolio présente l'aptitude à la culture de l'arachide au Sénégal et de la pomme de terre en Biélorussie. Le seuil de forte aptitude est fixé à 0,70. Les scripts récupérés concernent principalement le Sénégal; les deux cartes correspondent à des résultats déjà publiés. Le modèle ne prédit pas directement les rendements et nécessite une validation de terrain.

**Author:** Dmitry Petrov · BIOGEO
