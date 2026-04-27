# LWP / Nd / Albedo and TIC-LC Processing

This repository contains Python scripts and tests for processing MODIS, CloudSat, and CALIPSO related cloud products, with a focus on low-cloud LWP, Nd, albedo, TIC-LC scene extraction, Ma LUT aggregation, and TIC shortwave radiative-bias diagnostics.

## Main Workflow

The current codebase covers several processing stages:

1. Index active satellite products.
2. Build daily CALIPSO/CloudSat sampled masks.
3. Subset MODIS-derived daily fields by active-sensor sampling.
4. Classify TIC-over-low-cloud scenes.
5. Extract TIC-LC COT/CER and geometry fields.
6. Aggregate Ma LUT corrected products.
7. Compute derived LWP, Nd, albedo, and TIC shortwave radiative-bias diagnostics.
8. Export NetCDF products and report-ready figures.

## Repository Contents

- `scripts/`: processing, aggregation, QA, and plotting scripts.
- `tests/`: unit tests for key processing functions.
- `material/`: selected small Markdown notes and planning documents only.
- `GITHUB_UPLOAD_SELECTION.md`: recommended file list for GitHub upload.
- `requirements.txt`: minimal Python dependencies.

Large raw and generated data are intentionally excluded from Git:

- MODIS / CloudSat / CALIPSO HDF files
- NetCDF output products
- batch CSV outputs
- archive files
- paper PDFs

## Setup

```bash
pip install -r requirements.txt
```

## Tests

```bash
pytest
```

## Notes

This repository should be treated as the code and documentation layer of the project. Large science data products should be stored outside Git and referenced in documentation with paths, checksums, or external archive links.
