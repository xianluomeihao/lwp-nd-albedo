#!/usr/bin/env python
"""
Add scene/planetary albedo variables to the advisor-facing SHZ product.

The existing SHZ.nc albedo variables are cloud albedo estimates from
tau / (tau + 7.7).  This script adds a simple scene/planetary albedo
diagnostic that includes the clear-sky part of the grid cell:

    A_scene = CF_LC * A_cloud + (1 - CF_LC) * A_clear

For the clear-sky/background term, the default is the CloudSat
2B-FLXHR-LIDAR VData field "Albedo" aggregated onto the same Stage E
support grid as the shortwave fields.  In the FLXHR context this is best
treated as a surface/background albedo used for the clear part of the
simple scene-albedo parameterization, not as a CERES-style observed TOA
clear-sky planetary albedo.  A constant fallback can be used when the
FLXHR field cannot be read for a row.
"""

from __future__ import annotations

import argparse
import calendar
import csv
import shutil
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from active_product_utils import read_vdata_field  # noqa: E402
from export_shz_nc import FILL_VALUE, project_row_to_output_row  # noqa: E402


NEW_VARIABLE_SPECS = {
    "Clear_sky_albedo": {
        "long_name": "Surface/background albedo from FLXHR-LIDAR Albedo used for the clear part of scene albedo",
        "units": "1",
    },
    "Planetary_albedo_raw": {
        "long_name": "Scene albedo including clear-sky part, using raw cloud albedo",
        "units": "1",
    },
    "Planetary_albedo_corrected": {
        "long_name": "Scene albedo including clear-sky part, using corrected cloud albedo",
        "units": "1",
    },
    "Planetary_albedo_delta": {
        "long_name": "Corrected minus raw scene albedo including clear-sky part",
        "units": "1",
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Add planetary/scene albedo variables to SHZ.nc without rerunning Stage A-E."
    )
    parser.add_argument(
        "--input-shz",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_lc_stagee_daily_cubes\SHZ.nc"),
        help="Existing SHZ.nc file.",
    )
    parser.add_argument(
        "--delivery-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_delivery_with_lc_sw"),
        help="Stage E delivery CSV root with source_flxhr and row_index columns.",
    )
    parser.add_argument(
        "--output-shz",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_lc_stagee_daily_cubes\SHZ_planetary_albedo.nc"),
        help="Output NetCDF path.",
    )
    parser.add_argument("--year-start", type=int, default=2007)
    parser.add_argument("--year-end", type=int, default=2017)
    parser.add_argument(
        "--date-start",
        type=str,
        default=None,
        help="Optional first date in YYYYMMDD. Overrides --year-start for processed days only.",
    )
    parser.add_argument(
        "--date-end",
        type=str,
        default=None,
        help="Optional last date in YYYYMMDD. Overrides --year-end for processed days only.",
    )
    parser.add_argument(
        "--fallback-clear-albedo",
        type=float,
        default=0.08,
        help=(
            "Fallback clear/background albedo used only when the FLXHR Albedo field is unavailable. "
            "Use NaN to disable fallback."
        ),
    )
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def parse_float_or_nan(value: str | None) -> float:
    try:
        return float(value) if value not in {"", None} else np.nan
    except (TypeError, ValueError):
        return np.nan


def delivery_path(delivery_root: Path, day_token: str) -> Path | None:
    path = delivery_root / day_token[:4] / f"ma_delivery_{day_token}.csv"
    return path if path.exists() else None


def sanitize_albedo(values: np.ndarray) -> np.ndarray:
    out = np.asarray(values, dtype=np.float32)
    out[(~np.isfinite(out)) | (out < 0.0) | (out > 1.0)] = np.nan
    return out


def aggregate_clear_albedo_from_delivery(
    delivery_csv: Path,
    *,
    fallback_clear_albedo: float,
) -> tuple[np.ndarray, int, int]:
    sums = np.zeros((180, 360), dtype=np.float64)
    counts = np.zeros((180, 360), dtype=np.int32)
    hdf_cache: dict[str, np.ndarray | None] = {}
    fallback_count = 0
    read_error_count = 0
    use_fallback = np.isfinite(fallback_clear_albedo)

    with delivery_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if int(parse_float_or_nan(row.get("qc_passed"))) != 1:
                continue

            grid_row = int(parse_float_or_nan(row.get("grid_row")))
            grid_col = int(parse_float_or_nan(row.get("grid_col")))
            row_index = int(parse_float_or_nan(row.get("row_index")))
            source_flxhr = row.get("source_flxhr") or ""
            out_row = project_row_to_output_row(grid_row)

            albedo_value = np.nan
            if source_flxhr:
                cached = hdf_cache.get(source_flxhr)
                if source_flxhr not in hdf_cache:
                    try:
                        cached = sanitize_albedo(read_vdata_field(Path(source_flxhr), "Albedo").reshape(-1))
                    except Exception:
                        cached = None
                        read_error_count += 1
                    hdf_cache[source_flxhr] = cached

                if cached is not None and 0 <= row_index < cached.size:
                    albedo_value = float(cached[row_index])

            if not np.isfinite(albedo_value) and use_fallback:
                albedo_value = float(fallback_clear_albedo)
                fallback_count += 1

            if np.isfinite(albedo_value):
                sums[out_row, grid_col] += albedo_value
                counts[out_row, grid_col] += 1

    out = np.full((180, 360), np.nan, dtype=np.float32)
    valid = counts > 0
    out[valid] = (sums[valid] / counts[valid]).astype(np.float32)
    return out, fallback_count, read_error_count


def read_shz_slice(var: any, year_index: int, day_index: int) -> np.ndarray:
    data = var[year_index, day_index, :, :]
    if np.ma.isMaskedArray(data):
        arr = np.asarray(data.filled(np.nan), dtype=np.float32)
    else:
        arr = np.asarray(data, dtype=np.float32)
    fill_value = getattr(var, "_FillValue", FILL_VALUE)
    arr[arr == fill_value] = np.nan
    return arr


def to_file_values(data: np.ndarray) -> np.ndarray:
    return np.where(np.isfinite(data), data, FILL_VALUE).astype(np.float32, copy=False)


def ensure_new_variables(ds: Dataset) -> None:
    for name, spec in NEW_VARIABLE_SPECS.items():
        if name in ds.variables:
            continue
        var = ds.createVariable(
            name,
            "f4",
            ("year", "day", "lat", "lon"),
            zlib=True,
            complevel=4,
            shuffle=True,
            chunksizes=(1, 1, 180, 360),
            fill_value=FILL_VALUE,
        )
        var.long_name = spec["long_name"]
        var.units = spec["units"]
        var[:] = FILL_VALUE


def build_planetary_albedo_product(
    *,
    input_shz: Path,
    output_shz: Path,
    delivery_root: Path,
    year_start: int,
    year_end: int,
    fallback_clear_albedo: float,
    date_start: str | None,
    date_end: str | None,
    overwrite: bool,
) -> None:
    if output_shz.exists():
        if not overwrite:
            raise FileExistsError(f"Output already exists: {output_shz}")
        output_shz.unlink()
    output_shz.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(input_shz, output_shz)

    total_fallback_rows = 0
    total_read_errors = 0
    processed_days = 0

    with Dataset(output_shz, "r+") as ds:
        ensure_new_variables(ds)
        years = [int(v) for v in ds.variables["year"][:]]
        year_to_index = {year: idx for idx, year in enumerate(years)}
        start_dt = datetime.strptime(date_start, "%Y%m%d") if date_start else None
        end_dt = datetime.strptime(date_end, "%Y%m%d") if date_end else None

        for year in range(year_start, year_end + 1):
            if year not in year_to_index:
                continue
            year_index = year_to_index[year]
            for day_index in range(366):
                if day_index == 365 and not calendar.isleap(year):
                    continue
                day = datetime.strptime(f"{year}{day_index + 1:03d}", "%Y%j")
                if start_dt is not None and day < start_dt:
                    continue
                if end_dt is not None and day > end_dt:
                    continue
                day_token = day.strftime("%Y%m%d")
                csv_path = delivery_path(delivery_root, day_token)
                if csv_path is None:
                    continue

                clear_albedo, fallback_rows, read_errors = aggregate_clear_albedo_from_delivery(
                    csv_path,
                    fallback_clear_albedo=fallback_clear_albedo,
                )
                total_fallback_rows += fallback_rows
                total_read_errors += read_errors

                cloud_fraction = read_shz_slice(ds.variables["Cloud_fraction"], year_index, day_index)
                albedo_raw = read_shz_slice(ds.variables["Albedo_raw"], year_index, day_index)
                albedo_corr = read_shz_slice(ds.variables["Albedo_corrected"], year_index, day_index)

                valid_raw = (
                    np.isfinite(cloud_fraction)
                    & np.isfinite(clear_albedo)
                    & np.isfinite(albedo_raw)
                    & (cloud_fraction >= 0.0)
                    & (cloud_fraction <= 1.0)
                    & (albedo_raw >= 0.0)
                    & (albedo_raw <= 1.0)
                    & (clear_albedo >= 0.0)
                    & (clear_albedo <= 1.0)
                )
                valid_corr = valid_raw & np.isfinite(albedo_corr) & (albedo_corr >= 0.0) & (albedo_corr <= 1.0)

                planetary_raw = np.full((180, 360), np.nan, dtype=np.float32)
                planetary_corr = np.full((180, 360), np.nan, dtype=np.float32)
                planetary_delta = np.full((180, 360), np.nan, dtype=np.float32)

                planetary_raw[valid_raw] = (
                    cloud_fraction[valid_raw] * albedo_raw[valid_raw]
                    + (1.0 - cloud_fraction[valid_raw]) * clear_albedo[valid_raw]
                ).astype(np.float32)
                planetary_corr[valid_corr] = (
                    cloud_fraction[valid_corr] * albedo_corr[valid_corr]
                    + (1.0 - cloud_fraction[valid_corr]) * clear_albedo[valid_corr]
                ).astype(np.float32)
                planetary_delta[valid_corr] = (
                    planetary_corr[valid_corr] - planetary_raw[valid_corr]
                ).astype(np.float32)

                ds.variables["Clear_sky_albedo"][year_index, day_index, :, :] = to_file_values(clear_albedo)
                ds.variables["Planetary_albedo_raw"][year_index, day_index, :, :] = to_file_values(planetary_raw)
                ds.variables["Planetary_albedo_corrected"][year_index, day_index, :, :] = to_file_values(planetary_corr)
                ds.variables["Planetary_albedo_delta"][year_index, day_index, :, :] = to_file_values(planetary_delta)
                processed_days += 1
                print(f"[PLANETARY] {day_token} fallback_rows={fallback_rows} read_errors={read_errors}")

        ds.scene_albedo_formula = "A_scene = CF_LC * A_cloud + (1 - CF_LC) * A_clear"
        ds.scene_albedo_clear_source = (
            "CloudSat 2B-FLXHR-LIDAR VData Albedo aggregated over Stage E qc_passed rows; "
            "used as surface/background albedo for the clear fraction, not as observed TOA clear-sky planetary albedo"
        )
        ds.scene_albedo_fallback_clear_albedo = fallback_clear_albedo

    print(
        f"[OK] wrote {output_shz}; processed_days={processed_days}; "
        f"fallback_rows={total_fallback_rows}; read_errors={total_read_errors}"
    )


def main() -> int:
    args = parse_args()
    build_planetary_albedo_product(
        input_shz=args.input_shz,
        output_shz=args.output_shz,
        delivery_root=args.delivery_root,
        year_start=args.year_start,
        year_end=args.year_end,
        fallback_clear_albedo=args.fallback_clear_albedo,
        date_start=args.date_start,
        date_end=args.date_end,
        overwrite=args.overwrite,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
