#!/usr/bin/env python
"""
Aggregate Stage E delivery CSVs into teacher-facing year/day/lat/lon NetCDF cubes.
"""

from __future__ import annotations

import argparse
import csv
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

import numpy as np
from netCDF4 import Dataset


LAT_VALUES_ASC = np.arange(-89.5, 90.0, 1.0, dtype=np.float32)
LON_VALUES_ASC = np.arange(-179.5, 180.0, 1.0, dtype=np.float32)
DAY_VALUES = np.arange(1, 367, dtype=np.int32)
FILL_VALUE = np.float32(-9.999)

VARIABLE_SPECS = {
    "LC_fraction": {
        "long_name": "Lower-cloud fraction for TIC-overlap liquid-cloud scenes",
        "units": "1",
    },
    "LC_SW_down_allsky_top": {
        "long_name": "Downwelling shortwave flux at low-cloud top from FLXHR all-sky FD",
        "units": "W m-2",
    },
    "LC_SW_down_clear_top": {
        "long_name": "Downwelling shortwave flux at low-cloud top from FLXHR clear-sky FD_NC",
        "units": "W m-2",
    },
    "LC_SW_down_delta": {
        "long_name": "All-sky minus clear-sky downwelling shortwave flux at low-cloud top",
        "units": "W m-2",
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export Stage E delivery variables to year/day/lat/lon NetCDF cubes.")
    parser.add_argument(
        "--ma-delivery-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_delivery"),
        help="Directory containing year subdirectories of ma_delivery_YYYYMMDD.csv files.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_lc_stagee_daily_cubes"),
        help="Directory where year/day/lat/lon NetCDF files will be written.",
    )
    parser.add_argument("--year-start", type=int, required=True, help="First year to include.")
    parser.add_argument("--year-end", type=int, required=True, help="Last year to include.")
    parser.add_argument(
        "--no-qc-only",
        dest="qc_only",
        action="store_false",
        help="Include all delivery rows instead of only qc_passed == 1 rows.",
    )
    parser.add_argument(
        "--qc-only",
        dest="qc_only",
        action="store_true",
        default=True,
        help="Only include qc_passed == 1 rows (default).",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing NetCDF files.")
    return parser.parse_args()


def project_row_to_output_row(grid_row: int) -> int:
    return 179 - grid_row


def parse_delivery_day(path: Path) -> datetime:
    day_token = path.stem.split("_")[-1]
    return datetime.strptime(day_token, "%Y%m%d")


def parse_float_or_nan(value: str | None) -> float:
    try:
        return float(value) if value not in {"", None} else np.nan
    except (TypeError, ValueError):
        return np.nan


def aggregate_delivery_file(
    delivery_path: Path,
    *,
    variable_names: tuple[str, ...] | list[str],
    qc_only: bool,
) -> dict[str, np.ndarray]:
    sums = {name: np.zeros((180, 360), dtype=np.float64) for name in variable_names}
    counts = {name: np.zeros((180, 360), dtype=np.int32) for name in variable_names}

    with delivery_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if qc_only and int(parse_float_or_nan(row.get("qc_passed"))) != 1:
                continue
            grid_row = int(parse_float_or_nan(row.get("grid_row")))
            grid_col = int(parse_float_or_nan(row.get("grid_col")))
            out_row = project_row_to_output_row(grid_row)
            for name in variable_names:
                value = parse_float_or_nan(row.get(name))
                if np.isfinite(value):
                    sums[name][out_row, grid_col] += value
                    counts[name][out_row, grid_col] += 1

    aggregated: dict[str, np.ndarray] = {}
    for name in variable_names:
        out = np.full((180, 360), np.nan, dtype=np.float32)
        valid = counts[name] > 0
        out[valid] = (sums[name][valid] / counts[name][valid]).astype(np.float32)
        aggregated[name] = out
    return aggregated


def create_output_dataset(
    output_path: Path,
    *,
    variable_name: str,
    years: list[int],
    overwrite: bool,
) -> Dataset:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        if not overwrite:
            raise FileExistsError(f"Output already exists: {output_path}")
        output_path.unlink()

    ds = Dataset(output_path, "w")
    ds.createDimension("year", len(years))
    ds.createDimension("day", 366)
    ds.createDimension("lat", 180)
    ds.createDimension("lon", 360)

    year_var = ds.createVariable("year", "i4", ("year",))
    year_var.long_name = "calendar year"
    year_var[:] = np.asarray(years, dtype=np.int32)

    day_var = ds.createVariable("day", "i4", ("day",))
    day_var.long_name = "day of year"
    day_var[:] = DAY_VALUES

    lat_var = ds.createVariable("lat", "f4", ("lat",))
    lat_var.standard_name = "latitude"
    lat_var.long_name = "latitude"
    lat_var.units = "degrees_north"
    lat_var[:] = LAT_VALUES_ASC

    lon_var = ds.createVariable("lon", "f4", ("lon",))
    lon_var.standard_name = "longitude"
    lon_var.long_name = "longitude"
    lon_var.units = "degrees_east"
    lon_var[:] = LON_VALUES_ASC

    data_var = ds.createVariable(
        variable_name,
        "f4",
        ("year", "day", "lat", "lon"),
        zlib=True,
        complevel=4,
        shuffle=True,
        fill_value=FILL_VALUE,
    )
    data_var.long_name = VARIABLE_SPECS[variable_name]["long_name"]
    data_var.units = VARIABLE_SPECS[variable_name]["units"]
    data_var[:] = FILL_VALUE

    ds.title = f"Daily {variable_name} over TIC-overlap low-cloud scenes"
    ds.summary = (
        "Derived from Stage E ma_delivery CSV files and stored on a year/day/lat/lon grid. "
        "Latitude follows -89.5 to 89.5 to match teacher-facing cube conventions."
    )
    ds.source = "D:/pyproject/lwp-nd-albedo/output/ma_delivery"
    ds.note = "Grid-cell values are daily means of profile rows mapped to 1-degree cells."
    return ds


def build_daily_cubes(
    *,
    ma_delivery_root: Path,
    output_root: Path,
    year_start: int,
    year_end: int,
    qc_only: bool,
    overwrite: bool,
) -> None:
    if year_end < year_start:
        raise ValueError("year_end must be >= year_start")

    years = list(range(year_start, year_end + 1))
    variable_names = tuple(VARIABLE_SPECS.keys())

    with ExitStack() as stack:
        datasets = {
            name: stack.enter_context(
                create_output_dataset(
                    output_root / f"{name}.nc",
                    variable_name=name,
                    years=years,
                    overwrite=overwrite,
                )
            )
            for name in variable_names
        }

        for year_index, year in enumerate(years):
            year_dir = ma_delivery_root / f"{year:04d}"
            if not year_dir.exists():
                print(f"[CUBE] skip {year} (missing directory)")
                continue
            for delivery_path in sorted(year_dir.glob("ma_delivery_*.csv")):
                day = parse_delivery_day(delivery_path)
                day_index = int(day.strftime("%j")) - 1
                aggregated = aggregate_delivery_file(
                    delivery_path,
                    variable_names=variable_names,
                    qc_only=qc_only,
                )
                for name in variable_names:
                    data = aggregated[name]
                    write_data = np.where(np.isfinite(data), data, FILL_VALUE).astype(np.float32, copy=False)
                    datasets[name].variables[name][year_index, day_index, :, :] = write_data
                print(f"[CUBE] {delivery_path.name} -> year={year} day={day_index + 1:03d}")


def main() -> int:
    args = parse_args()
    build_daily_cubes(
        ma_delivery_root=args.ma_delivery_root,
        output_root=args.output_root,
        year_start=args.year_start,
        year_end=args.year_end,
        qc_only=args.qc_only,
        overwrite=args.overwrite,
    )
    print(f"[DONE] wrote {len(VARIABLE_SPECS)} NetCDF cube files to {args.output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
