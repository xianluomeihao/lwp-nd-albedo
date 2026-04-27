#!/usr/bin/env python
"""
Aggregate derived MYD08_D3 daily NetCDF outputs into monthly/annual means
and a QA summary CSV.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import numpy as np
from netCDF4 import Dataset, date2num


TIME_UNITS = "days since 1970-01-01 00:00:00"
TIME_CALENDAR = "standard"

FLOAT_VARS = [
    "re_liquid",
    "tau_liquid",
    "lwp_liquid",
    "retrieval_fraction_liquid",
    "albedo_liquid",
    "nd_liquid_fad1p0",
    "nd_liquid_fad0p8",
    "re_1l",
    "tau_1l",
    "lwp_1l",
    "retrieval_fraction_1l",
    "albedo_1l",
    "nd_1l_fad1p0",
    "nd_1l_fad0p8",
]

QC_VARS = [
    "qc_valid_liquid",
    "qc_valid_1l",
]

SUMMARY_COLUMNS = [
    "date",
    "year",
    "month",
    "day_of_year",
    "source_file",
    "re_liquid_mean",
    "tau_liquid_mean",
    "lwp_liquid_mean",
    "retrieval_fraction_liquid_mean",
    "albedo_liquid_mean",
    "nd_liquid_fad1p0_mean",
    "nd_liquid_fad0p8_mean",
    "qc_valid_liquid_fraction",
    "re_1l_mean",
    "tau_1l_mean",
    "lwp_1l_mean",
    "retrieval_fraction_1l_mean",
    "albedo_1l_mean",
    "nd_1l_fad1p0_mean",
    "nd_1l_fad0p8_mean",
    "qc_valid_1l_fraction",
]


@dataclass(frozen=True)
class DailyFile:
    path: Path
    date: datetime


class RunningGridAccumulator:
    def __init__(self, shape: tuple[int, int]) -> None:
        self.sum = np.zeros(shape, dtype=np.float64)
        self.count = np.zeros(shape, dtype=np.int32)

    def update(self, values: np.ndarray) -> None:
        valid = np.isfinite(values)
        self.sum[valid] += values[valid]
        self.count[valid] += 1

    def finalize(self) -> np.ndarray:
        out = np.full(self.sum.shape, np.nan, dtype=np.float32)
        valid = self.count > 0
        out[valid] = (self.sum[valid] / self.count[valid]).astype(np.float32)
        return out


def read_time_slice(var: any) -> np.ndarray:
    data = var[0]
    if np.ma.isMaskedArray(data):
        arr = np.asarray(data.filled(np.nan), dtype=np.float32)
    else:
        arr = np.asarray(data, dtype=np.float32)

    fill_value = getattr(var, "_FillValue", None)
    if fill_value is not None:
        arr[arr == fill_value] = np.nan
    return arr


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aggregate daily derived MYD08_D3 NetCDF outputs into monthly/annual products."
    )
    parser.add_argument(
        "--input-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_derived"),
        help="Root directory containing daily derived NetCDF files by year.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_aggregated"),
        help="Directory where summary CSV and aggregated NetCDF files will be written.",
    )
    parser.add_argument("--year-start", type=int, default=2007, help="First year to aggregate.")
    parser.add_argument("--year-end", type=int, default=2017, help="Last year to aggregate.")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing monthly/annual output files and summary CSV.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List discovered files and planned outputs without writing results.",
    )
    return parser.parse_args()


def ensure_year_range(year_start: int, year_end: int) -> None:
    if year_end < year_start:
        raise ValueError(f"year_end ({year_end}) must be >= year_start ({year_start}).")


def discover_daily_files(input_root: Path, year_start: int, year_end: int) -> list[DailyFile]:
    daily_files: list[DailyFile] = []
    for year in range(year_start, year_end + 1):
        year_dir = input_root / str(year)
        for path in sorted(year_dir.glob("*_derived.nc")):
            date = parse_date_from_name(path)
            daily_files.append(DailyFile(path=path, date=date))
    return daily_files


def parse_date_from_name(path: Path) -> datetime:
    parts = path.name.split(".")
    if len(parts) < 2:
        raise ValueError(f"Unexpected file name: {path.name}")
    token = parts[1]
    if not token.startswith("A") or len(token) != 8:
        raise ValueError(f"Unexpected acquisition token: {token}")
    return datetime.strptime(token[1:], "%Y%j")


def get_metadata_template(sample_file: Path) -> tuple[np.ndarray, np.ndarray, dict[str, tuple[str, str]]]:
    with Dataset(sample_file) as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
        lon = np.asarray(ds.variables["lon"][:], dtype=np.float32)
        attrs: dict[str, tuple[str, str]] = {}
        for name in FLOAT_VARS:
            var = ds.variables[name]
            attrs[name] = (getattr(var, "long_name", name), getattr(var, "units", "1"))
        for name in QC_VARS:
            var = ds.variables[name]
            attrs[name] = (getattr(var, "long_name", name), "1")
        return lat, lon, attrs


def summarize_daily_file(daily_file: DailyFile) -> dict[str, object]:
    row: dict[str, object] = {
        "date": daily_file.date.strftime("%Y-%m-%d"),
        "year": daily_file.date.year,
        "month": daily_file.date.month,
        "day_of_year": int(daily_file.date.strftime("%j")),
        "source_file": str(daily_file.path),
    }
    with Dataset(daily_file.path) as ds:
        for name in FLOAT_VARS:
            arr = read_time_slice(ds.variables[name]).astype(np.float64)
            row[f"{name}_mean"] = float(np.nanmean(arr))
        for name in QC_VARS:
            arr = read_time_slice(ds.variables[name]).astype(np.float64)
            valid = np.isfinite(arr)
            row[f"{name}_fraction"] = float(np.mean(arr[valid])) if np.any(valid) else np.nan
    return row


def write_summary_csv(rows: list[dict[str, object]], output_csv: Path, overwrite: bool) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    if output_csv.exists() and not overwrite:
        raise FileExistsError(f"Summary CSV exists: {output_csv}")
    with output_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def init_aggregators(shape: tuple[int, int]) -> tuple[dict[str, RunningGridAccumulator], dict[str, RunningGridAccumulator]]:
    means = {name: RunningGridAccumulator(shape) for name in FLOAT_VARS}
    fracs = {name: RunningGridAccumulator(shape) for name in QC_VARS}
    return means, fracs


def aggregate_group(
    daily_files: Iterable[DailyFile],
    lat: np.ndarray,
    lon: np.ndarray,
    attrs: dict[str, tuple[str, str]],
    output_path: Path,
    title: str,
    summary: str,
    overwrite: bool,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Output exists: {output_path}")

    shape = (lat.size, lon.size)
    mean_aggs, frac_aggs = init_aggregators(shape)
    dates: list[datetime] = []
    source_files: list[str] = []

    for daily_file in daily_files:
        dates.append(daily_file.date)
        source_files.append(str(daily_file.path))
        with Dataset(daily_file.path) as ds:
            for name in FLOAT_VARS:
                values = read_time_slice(ds.variables[name])
                mean_aggs[name].update(values)
            for name in QC_VARS:
                values = read_time_slice(ds.variables[name])
                frac_aggs[name].update(values)

    if not dates:
        return

    midpoint = dates[len(dates) // 2]

    with Dataset(output_path, "w") as out_ds:
        out_ds.createDimension("time", 1)
        out_ds.createDimension("lat", lat.size)
        out_ds.createDimension("lon", lon.size)

        time_var = out_ds.createVariable("time", "f8", ("time",))
        time_var.units = TIME_UNITS
        time_var.calendar = TIME_CALENDAR
        time_var.long_name = "representative_time"
        time_var[:] = date2num(midpoint, units=TIME_UNITS, calendar=TIME_CALENDAR)

        lat_var = out_ds.createVariable("lat", "f4", ("lat",))
        lat_var.long_name = "latitude"
        lat_var.units = "degrees_north"
        lat_var[:] = lat

        lon_var = out_ds.createVariable("lon", "f4", ("lon",))
        lon_var.long_name = "longitude"
        lon_var.units = "degrees_east"
        lon_var[:] = lon

        for name in FLOAT_VARS:
            long_name, units = attrs[name]
            var = out_ds.createVariable(
                name,
                "f4",
                ("time", "lat", "lon"),
                zlib=True,
                complevel=4,
                shuffle=True,
                fill_value=np.float32(np.nan),
            )
            var.long_name = f"{long_name} aggregated over {len(dates)} daily files"
            var.units = units
            var.coordinates = "time lat lon"
            var[0, :, :] = mean_aggs[name].finalize()

        for name in QC_VARS:
            long_name, _ = attrs[name]
            out_name = f"{name}_fraction"
            var = out_ds.createVariable(
                out_name,
                "f4",
                ("time", "lat", "lon"),
                zlib=True,
                complevel=4,
                shuffle=True,
                fill_value=np.float32(np.nan),
            )
            var.long_name = f"Fraction of days with valid {long_name}"
            var.units = "1"
            var.coordinates = "time lat lon"
            var[0, :, :] = frac_aggs[name].finalize()

        out_ds.title = title
        out_ds.summary = summary
        out_ds.Conventions = "CF-1.8"
        out_ds.source_product = "Aggregated from daily MYD08_D3 derived NetCDF files"
        out_ds.source_file_count = len(dates)
        out_ds.source_files_first = source_files[0]
        out_ds.source_files_last = source_files[-1]
        out_ds.history = f"Created {datetime.now(timezone.utc).isoformat(timespec='seconds')}"


def group_by_month(daily_files: list[DailyFile]) -> dict[tuple[int, int], list[DailyFile]]:
    groups: dict[tuple[int, int], list[DailyFile]] = defaultdict(list)
    for daily_file in daily_files:
        groups[(daily_file.date.year, daily_file.date.month)].append(daily_file)
    return dict(sorted(groups.items()))


def group_by_year(daily_files: list[DailyFile]) -> dict[int, list[DailyFile]]:
    groups: dict[int, list[DailyFile]] = defaultdict(list)
    for daily_file in daily_files:
        groups[daily_file.date.year].append(daily_file)
    return dict(sorted(groups.items()))


def main() -> int:
    args = parse_args()
    ensure_year_range(args.year_start, args.year_end)

    daily_files = discover_daily_files(args.input_root, args.year_start, args.year_end)
    if not daily_files:
        print("No daily derived files found.")
        return 1

    print(
        f"Discovered {len(daily_files)} daily derived files under {args.input_root} "
        f"for years {args.year_start}-{args.year_end}."
    )

    summary_csv = args.output_root / f"qa_daily_summary_{args.year_start}_{args.year_end}.csv"
    monthly_groups = group_by_month(daily_files)
    yearly_groups = group_by_year(daily_files)

    if args.dry_run:
        print(f"[DRY-RUN] Summary CSV -> {summary_csv}")
        for (year, month), files in list(monthly_groups.items())[:3]:
            out_path = args.output_root / "monthly" / str(year) / f"MYD08_D3_derived_{year}{month:02d}_monthly.nc"
            print(f"[DRY-RUN] Monthly ({len(files)} files) -> {out_path}")
        for year, files in list(yearly_groups.items())[:3]:
            out_path = args.output_root / "annual" / str(year) / f"MYD08_D3_derived_{year}_annual.nc"
            print(f"[DRY-RUN] Annual ({len(files)} files) -> {out_path}")
        return 0

    lat, lon, attrs = get_metadata_template(daily_files[0].path)

    summary_rows = [summarize_daily_file(daily_file) for daily_file in daily_files]
    write_summary_csv(summary_rows, summary_csv, overwrite=args.overwrite)

    for (year, month), files in monthly_groups.items():
        out_path = args.output_root / "monthly" / str(year) / f"MYD08_D3_derived_{year}{month:02d}_monthly.nc"
        print(f"[MONTHLY] {year}-{month:02d} ({len(files)} files)")
        aggregate_group(
            daily_files=files,
            lat=lat,
            lon=lon,
            attrs=attrs,
            output_path=out_path,
            title=f"Monthly mean derived MYD08_D3 fields for {year}-{month:02d}",
            summary=f"Monthly mean from {len(files)} daily derived MYD08_D3 files.",
            overwrite=args.overwrite,
        )

    for year, files in yearly_groups.items():
        out_path = args.output_root / "annual" / str(year) / f"MYD08_D3_derived_{year}_annual.nc"
        print(f"[ANNUAL] {year} ({len(files)} files)")
        aggregate_group(
            daily_files=files,
            lat=lat,
            lon=lon,
            attrs=attrs,
            output_path=out_path,
            title=f"Annual mean derived MYD08_D3 fields for {year}",
            summary=f"Annual mean from {len(files)} daily derived MYD08_D3 files.",
            overwrite=args.overwrite,
        )

    print("Aggregation complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
