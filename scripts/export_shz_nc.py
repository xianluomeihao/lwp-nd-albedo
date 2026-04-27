#!/usr/bin/env python
"""
Export the advisor-facing SHZ.nc product on a year/day/lat/lon grid.

Inputs:
- MODIS derived daily fields (`retrieval_fraction_1l`) from output/myd08_d3_derived
- Ma-LUT daily 1-degree fields (`nd_*`, `albedo_*`) from G:/lwp-nd-albedo or another root
- Stage E delivery CSVs (`SW_TOA`, `LC_SW_down_clear_top`, `LC_SW_down_allsky_top`)

The final SHZ product uses the Stage E qc-passed support mask as the common
domain so that all variables in the file refer to the same TIC-overlap LC
sampled grid for a given day.
"""

from __future__ import annotations

import argparse
import calendar
import csv
from datetime import datetime
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

LAT_VALUES_ASC = np.arange(-89.5, 90.0, 1.0, dtype=np.float32)
LON_VALUES_ASC = np.arange(-179.5, 180.0, 1.0, dtype=np.float32)
DAY_VALUES = np.arange(1, 367, dtype=np.int32)
FILL_VALUE = np.float32(-9.999)

VARIABLE_SPECS = {
    "Cloud_fraction": {
        "long_name": "MODIS single-layer liquid cloud retrieval fraction on the Stage E support mask",
        "units": "1",
    },
    "Nd_raw": {
        "long_name": "Raw Nd from Ma daily 1-degree product on the Stage E support mask",
        "units": "cm-3",
    },
    "Nd_corrected": {
        "long_name": "Corrected Nd from Ma daily 1-degree product on the Stage E support mask",
        "units": "cm-3",
    },
    "Albedo_raw": {
        "long_name": "Raw albedo from Ma daily 1-degree product on the Stage E support mask",
        "units": "1",
    },
    "Albedo_corrected": {
        "long_name": "Corrected albedo from Ma daily 1-degree product on the Stage E support mask",
        "units": "1",
    },
    "SW_down_TOA": {
        "long_name": "Downwelling shortwave flux at TOA from Stage E delivery",
        "units": "W m-2",
    },
    "SW_down_clear_to_LC_top": {
        "long_name": "Downwelling shortwave flux to low-cloud top from FLXHR clear-sky FD_NC",
        "units": "W m-2",
    },
    "SW_down_allsky_to_LC_top": {
        "long_name": "Downwelling shortwave flux to low-cloud top from FLXHR all-sky FD",
        "units": "W m-2",
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export SHZ.nc on a year/day/lat/lon grid.")
    parser.add_argument(
        "--derived-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_derived"),
        help="Root directory containing derived MYD08_D3 daily NetCDF files by year.",
    )
    parser.add_argument(
        "--ma-daily-root",
        type=Path,
        default=Path(r"G:\lwp-nd-albedo"),
        help="Root directory containing daily 1-degree Ma-LUT NetCDF files by year.",
    )
    parser.add_argument(
        "--delivery-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_delivery_with_lc_sw"),
        help="Root directory containing Stage E ma_delivery CSVs with SW variables.",
    )
    parser.add_argument(
        "--output-path",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_lc_stagee_daily_cubes\SHZ.nc"),
        help="Output NetCDF path for the combined SHZ product.",
    )
    parser.add_argument("--year-start", type=int, default=2007, help="First year to include.")
    parser.add_argument("--year-end", type=int, default=2017, help="Last year to include.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite the output file if it exists.")
    return parser.parse_args()


def parse_float_or_nan(value: str | None) -> float:
    try:
        return float(value) if value not in {"", None} else np.nan
    except (TypeError, ValueError):
        return np.nan


def project_row_to_output_row(grid_row: int) -> int:
    return 179 - grid_row


def read_time_slice_2d(var: any) -> np.ndarray:
    data = var[0]
    if np.ma.isMaskedArray(data):
        arr = np.asarray(data.filled(np.nan), dtype=np.float32)
    else:
        arr = np.asarray(data, dtype=np.float32)
    fill_value = getattr(var, "_FillValue", None)
    if fill_value is not None:
        arr[arr == fill_value] = np.nan
    return arr


def ensure_lat_ascending(data: np.ndarray, lat_values: np.ndarray) -> np.ndarray:
    if float(lat_values[0]) > float(lat_values[-1]):
        return np.asarray(data[::-1, :], dtype=np.float32)
    return np.asarray(data, dtype=np.float32)


def derived_daily_path(derived_root: Path, day: datetime) -> Path | None:
    raise NotImplementedError


def ma_daily_path(ma_daily_root: Path, day: datetime) -> Path | None:
    raise NotImplementedError


def delivery_path(delivery_root: Path, day: datetime) -> Path | None:
    raise NotImplementedError


def build_derived_index(derived_root: Path, years: list[int]) -> dict[str, Path]:
    index: dict[str, Path] = {}
    for year in years:
        year_dir = derived_root / f"{year:04d}"
        if not year_dir.exists():
            continue
        for path in sorted(year_dir.glob("MYD08_D3.A*.nc")):
            parts = path.name.split(".")
            if len(parts) < 2:
                continue
            token = parts[1]
            if token.startswith("A") and len(token) == 8:
                day = datetime.strptime(token[1:], "%Y%j").strftime("%Y%m%d")
                index[day] = path
    return index


def build_ma_daily_index(ma_daily_root: Path, years: list[int]) -> dict[str, Path]:
    index: dict[str, Path] = {}
    for year in years:
        year_dir = ma_daily_root / f"{year:04d}"
        if not year_dir.exists():
            continue
        for path in sorted(year_dir.glob("*_daily_1deg.nc")):
            stem = path.stem
            if stem.endswith("_daily_1deg"):
                day = stem.replace("MA_LUT_", "").replace("_daily_1deg", "")
                if len(day) == 8 and day.isdigit():
                    index[day] = path
    return index


def build_delivery_index(delivery_root: Path, years: list[int]) -> dict[str, Path]:
    index: dict[str, Path] = {}
    for year in years:
        year_dir = delivery_root / f"{year:04d}"
        if not year_dir.exists():
            continue
        for path in sorted(year_dir.glob("ma_delivery_*.csv")):
            day = path.stem.replace("ma_delivery_", "")
            if len(day) == 8 and day.isdigit():
                index[day] = path
    return index


def read_derived_cloud_fraction(path: Path) -> np.ndarray:
    with Dataset(path) as ds:
        data = read_time_slice_2d(ds.variables["retrieval_fraction_1l"])
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
    return ensure_lat_ascending(data, lat)


def read_ma_daily_fields(path: Path) -> dict[str, np.ndarray]:
    with Dataset(path) as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
        return {
            "Nd_raw": ensure_lat_ascending(read_time_slice_2d(ds.variables["nd_raw_fad1p0"]), lat),
            "Nd_corrected": ensure_lat_ascending(read_time_slice_2d(ds.variables["nd_corr_fad1p0"]), lat),
            "Albedo_raw": ensure_lat_ascending(read_time_slice_2d(ds.variables["albedo_raw"]), lat),
            "Albedo_corrected": ensure_lat_ascending(read_time_slice_2d(ds.variables["albedo_corr"]), lat),
        }


def aggregate_delivery_file(delivery_csv: Path) -> tuple[dict[str, np.ndarray], np.ndarray]:
    sums = {
        "SW_down_TOA": np.zeros((180, 360), dtype=np.float64),
        "SW_down_clear_to_LC_top": np.zeros((180, 360), dtype=np.float64),
        "SW_down_allsky_to_LC_top": np.zeros((180, 360), dtype=np.float64),
    }
    counts = {name: np.zeros((180, 360), dtype=np.int32) for name in sums}

    with delivery_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if int(parse_float_or_nan(row.get("qc_passed"))) != 1:
                continue
            grid_row = int(parse_float_or_nan(row.get("grid_row")))
            grid_col = int(parse_float_or_nan(row.get("grid_col")))
            out_row = project_row_to_output_row(grid_row)
            for out_name, csv_name in [
                ("SW_down_TOA", "SW_TOA"),
                ("SW_down_clear_to_LC_top", "LC_SW_down_clear_top"),
                ("SW_down_allsky_to_LC_top", "LC_SW_down_allsky_top"),
            ]:
                value = parse_float_or_nan(row.get(csv_name))
                if np.isfinite(value):
                    sums[out_name][out_row, grid_col] += value
                    counts[out_name][out_row, grid_col] += 1

    aggregated = {}
    for name in sums:
        out = np.full((180, 360), np.nan, dtype=np.float32)
        valid = counts[name] > 0
        out[valid] = (sums[name][valid] / counts[name][valid]).astype(np.float32)
        aggregated[name] = out
    stagee_mask = counts["SW_down_TOA"] > 0
    return aggregated, stagee_mask


def mask_to_stagee_support(data: np.ndarray, support_mask: np.ndarray) -> np.ndarray:
    out = np.full(data.shape, np.nan, dtype=np.float32)
    valid = support_mask & np.isfinite(data)
    out[valid] = data[valid].astype(np.float32)
    return out


def create_output_dataset(output_path: Path, *, years: list[int], overwrite: bool) -> Dataset:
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

    for name, spec in VARIABLE_SPECS.items():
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

    ds.title = "Daily SHZ teacher-facing merged product"
    ds.summary = (
        "Merged year/day/lat/lon product combining MODIS LC cloud fraction, "
        "Ma daily Nd/albedo, and Stage E shortwave fields on the common Stage E support mask."
    )
    ds.note = (
        "Cloud_fraction uses MODIS retrieval_fraction_1l. Nd/albedo use Ma daily 1-degree fields. "
        "All variables are masked to Stage E qc_passed support for consistency."
    )
    return ds


def build_shz_nc(
    *,
    derived_root: Path,
    ma_daily_root: Path,
    delivery_root: Path,
    output_path: Path,
    year_start: int,
    year_end: int,
    overwrite: bool,
) -> None:
    if year_end < year_start:
        raise ValueError("year_end must be >= year_start")

    years = list(range(year_start, year_end + 1))
    derived_index = build_derived_index(derived_root, years)
    ma_daily_index = build_ma_daily_index(ma_daily_root, years)
    delivery_index = build_delivery_index(delivery_root, years)
    with create_output_dataset(output_path, years=years, overwrite=overwrite) as ds:
        for year_index, year in enumerate(years):
            for day_index in range(366):
                if day_index == 365 and not calendar.isleap(year):
                    continue
                day = datetime.strptime(f"{year}{day_index + 1:03d}", "%Y%j")
                day_token = day.strftime("%Y%m%d")
                delivery_csv = delivery_index.get(day_token)
                if delivery_csv is None:
                    continue

                sw_fields, stagee_mask = aggregate_delivery_file(delivery_csv)
                if not np.any(stagee_mask):
                    continue

                derived_path_today = derived_index.get(day_token)
                ma_path_today = ma_daily_index.get(day_token)

                cloud_fraction = np.full((180, 360), np.nan, dtype=np.float32)
                if derived_path_today is not None:
                    cloud_fraction = mask_to_stagee_support(
                        read_derived_cloud_fraction(derived_path_today),
                        stagee_mask,
                    )

                ma_fields = {
                    "Nd_raw": np.full((180, 360), np.nan, dtype=np.float32),
                    "Nd_corrected": np.full((180, 360), np.nan, dtype=np.float32),
                    "Albedo_raw": np.full((180, 360), np.nan, dtype=np.float32),
                    "Albedo_corrected": np.full((180, 360), np.nan, dtype=np.float32),
                }
                if ma_path_today is not None:
                    raw_ma = read_ma_daily_fields(ma_path_today)
                    ma_fields = {
                        name: mask_to_stagee_support(data, stagee_mask)
                        for name, data in raw_ma.items()
                    }

                merged = {
                    "Cloud_fraction": cloud_fraction,
                    **ma_fields,
                    "SW_down_TOA": sw_fields["SW_down_TOA"],
                    "SW_down_clear_to_LC_top": sw_fields["SW_down_clear_to_LC_top"],
                    "SW_down_allsky_to_LC_top": sw_fields["SW_down_allsky_to_LC_top"],
                }

                for name, data in merged.items():
                    ds.variables[name][year_index, day_index, :, :] = np.where(
                        np.isfinite(data), data, FILL_VALUE
                    ).astype(np.float32, copy=False)
                print(f"[SHZ] {day_token} -> year={year} day={day_index + 1:03d}")


def main() -> int:
    args = parse_args()
    build_shz_nc(
        derived_root=args.derived_root,
        ma_daily_root=args.ma_daily_root,
        delivery_root=args.delivery_root,
        output_path=args.output_path,
        year_start=args.year_start,
        year_end=args.year_end,
        overwrite=args.overwrite,
    )
    print(f"[OK] wrote {args.output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
