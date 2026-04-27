#!/usr/bin/env python
"""
Aggregate Ma LUT orbit CSV files into daily 1-degree NetCDF products.

Each input row contains:
- lat/lon
- TIC ice optical thickness (COT_ice)
- raw MODIS low-cloud COT/CER (COT_liq, CER_liq)
- LUT-corrected low-cloud COT/CER (COT_liq_corr, CER_liq_corr)

The script maps rows onto the MODIS 1-degree grid, computes daily per-grid means
for raw/corrected COT and CER, then derives:
- LWP using the adiabatic relation LWP = 5/9 * tau * re_um
- Nd using the existing project parameterization
- albedo using the existing project parameterization
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

import numpy as np
from netCDF4 import Dataset, date2num

from process_myd08_d3_l3 import DEFAULT_GAMMA, DEFAULT_ND_ALPHA, ND_MAX_CM3, calc_albedo, calc_nd_cm3


TIME_UNITS = "days since 1970-01-01 00:00:00"
TIME_CALENDAR = "standard"
GRID_SHAPE = (180, 360)
LAT_VALUES = np.arange(89.5, -90.0, -1.0, dtype=np.float32)
LON_VALUES = np.arange(-179.5, 180.0, 1.0, dtype=np.float32)

SUMMARY_COLUMNS = [
    "date",
    "year",
    "day_of_year",
    "source_file_count",
    "row_count_total",
    "row_count_geo_valid",
    "row_count_raw_valid",
    "row_count_corr_valid",
    "grid_count_total",
    "grid_count_corr",
    "profile_count_total_sum",
    "profile_count_corr_sum",
    "cot_ice_mean_global",
    "cot_liq_raw_mean_global",
    "cer_liq_raw_mean_global",
    "cot_liq_corr_mean_global",
    "cer_liq_corr_mean_global",
    "lwp_raw_mean_global",
    "lwp_corr_mean_global",
    "nd_raw_fad1p0_mean_global",
    "nd_corr_fad1p0_mean_global",
    "albedo_raw_mean_global",
    "albedo_corr_mean_global",
]


@dataclass(frozen=True)
class OrbitFile:
    date: str
    orbit_key: str
    path: Path


class RunningGridAccumulator:
    def __init__(self, shape: tuple[int, int]) -> None:
        self.sum = np.zeros(shape, dtype=np.float64)
        self.count = np.zeros(shape, dtype=np.int32)

    def update(
        self,
        row_idx: np.ndarray,
        col_idx: np.ndarray,
        values: np.ndarray,
        valid_mask: np.ndarray,
    ) -> None:
        if not np.any(valid_mask):
            return
        rows = row_idx[valid_mask]
        cols = col_idx[valid_mask]
        vals = values[valid_mask].astype(np.float64, copy=False)
        np.add.at(self.sum, (rows, cols), vals)
        np.add.at(self.count, (rows, cols), 1)

    def finalize(self) -> np.ndarray:
        out = np.full(self.sum.shape, np.nan, dtype=np.float32)
        valid = self.count > 0
        out[valid] = (self.sum[valid] / self.count[valid]).astype(np.float32)
        return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aggregate Ma LUT orbit CSV files into daily 1-degree corrected products."
    )
    parser.add_argument(
        "--ma-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\ma"),
        help="Root directory containing year subdirectories of Ma LUT CSV files.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_lut_daily_1deg"),
        help="Output directory for daily NetCDF files and summary CSV.",
    )
    parser.add_argument(
        "--daily-filename-template",
        type=str,
        default="MA_LUT_{day}_daily_1deg.nc",
        help=(
            "Filename template for daily NetCDF files. Use {day} as the YYYYMMDD placeholder, "
            "for example '{day}_daily_1deg.nc'."
        ),
    )
    parser.add_argument("--year-start", type=int, default=2007, help="First year to process.")
    parser.add_argument("--year-end", type=int, default=2007, help="Last year to process.")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing daily NetCDF files and summary CSV.",
    )
    return parser.parse_args()


def ensure_year_range(year_start: int, year_end: int) -> None:
    if year_end < year_start:
        raise ValueError(f"year_end ({year_end}) must be >= year_start ({year_start}).")


def format_daily_filename(day: str, template: str) -> str:
    if "{day}" not in template:
        raise ValueError("daily filename template must contain the '{day}' placeholder.")
    try:
        filename = template.format(day=day)
    except KeyError as exc:
        raise ValueError(
            "daily filename template may only reference the '{day}' placeholder."
        ) from exc
    if not filename:
        raise ValueError("daily filename template produced an empty filename.")
    return filename


def discover_orbit_files(ma_root: Path, year_start: int, year_end: int) -> list[OrbitFile]:
    files: list[OrbitFile] = []
    for year in range(year_start, year_end + 1):
        year_dir = ma_root / str(year)
        if not year_dir.exists():
            print(f"[WARN] Missing year directory: {year_dir}")
            continue
        for path in sorted(year_dir.glob("*.csv")):
            stem = path.stem
            if "-" not in stem:
                print(f"[WARN] Skip unexpected file name: {path.name}")
                continue
            date_token, orbit_key = stem.split("-", 1)
            if len(date_token) != 8 or not date_token.isdigit():
                print(f"[WARN] Skip unexpected date token: {path.name}")
                continue
            files.append(OrbitFile(date=date_token, orbit_key=orbit_key, path=path))
    return files


def group_by_date(files: Iterable[OrbitFile]) -> dict[str, list[OrbitFile]]:
    grouped: dict[str, list[OrbitFile]] = defaultdict(list)
    for item in files:
        grouped[item.date].append(item)
    return dict(sorted(grouped.items()))


def modis_grid_indices(latitudes: np.ndarray, longitudes: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    lat_arr = np.asarray(latitudes, dtype=np.float64).reshape(-1)
    lon_arr = np.asarray(longitudes, dtype=np.float64).reshape(-1)
    valid = np.isfinite(lat_arr) & np.isfinite(lon_arr)
    valid &= lat_arr >= -90.0
    valid &= lat_arr <= 90.0
    valid &= lon_arr >= -180.0
    valid &= lon_arr <= 180.0

    row_idx = np.full(lat_arr.shape, -1, dtype=np.int16)
    col_idx = np.full(lon_arr.shape, -1, dtype=np.int16)
    if np.any(valid):
        row_idx[valid] = np.abs(np.floor(lat_arr[valid]).astype(np.int16) - 90) % 180
        col_idx[valid] = np.floor(lon_arr[valid]).astype(np.int16) + 180
        col_idx[valid] = np.clip(col_idx[valid], 0, 359)
    return row_idx, col_idx, valid


def calc_lwp_gm2(tau: np.ndarray, re_um: np.ndarray) -> np.ndarray:
    return ((5.0 / 9.0) * tau.astype(np.float64) * re_um.astype(np.float64)).astype(np.float32)


def read_orbit_csv(path: Path) -> dict[str, np.ndarray]:
    columns: dict[str, list[float]] = defaultdict(list)
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            for key in [
                "lat",
                "lon",
                "COT_ice",
                "COT_liq",
                "CER_liq",
                "COT_liq_corr",
                "CER_liq_corr",
            ]:
                value = row.get(key, "")
                try:
                    columns[key].append(float(value))
                except (TypeError, ValueError):
                    columns[key].append(np.nan)
    return {key: np.asarray(values, dtype=np.float32) for key, values in columns.items()}


def create_float_var(ds: Dataset, name: str, long_name: str, units: str) -> any:
    var = ds.createVariable(
        name,
        "f4",
        ("time", "lat", "lon"),
        zlib=True,
        complevel=4,
        shuffle=True,
        fill_value=np.float32(np.nan),
    )
    var.long_name = long_name
    var.units = units
    var.coordinates = "time lat lon"
    return var


def create_int_var(ds: Dataset, name: str, long_name: str) -> any:
    var = ds.createVariable(
        name,
        "i4",
        ("time", "lat", "lon"),
        zlib=True,
        complevel=4,
        shuffle=True,
        fill_value=np.int32(-1),
    )
    var.long_name = long_name
    var.units = "1"
    var.coordinates = "time lat lon"
    return var


def nanmean_or_nan(values: np.ndarray) -> float:
    valid = np.isfinite(values)
    return float(np.nanmean(values)) if np.any(valid) else np.nan


def write_daily_netcdf(
    output_path: Path,
    day: str,
    source_files: list[OrbitFile],
    data: dict[str, np.ndarray],
    overwrite: bool,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Output already exists: {output_path}")

    date_obj = datetime.strptime(day, "%Y%m%d")

    with Dataset(output_path, "w") as ds:
        ds.createDimension("time", 1)
        ds.createDimension("lat", LAT_VALUES.size)
        ds.createDimension("lon", LON_VALUES.size)

        time_var = ds.createVariable("time", "f8", ("time",))
        time_var.units = TIME_UNITS
        time_var.calendar = TIME_CALENDAR
        time_var.long_name = "time"
        time_var[:] = date2num(date_obj, units=TIME_UNITS, calendar=TIME_CALENDAR)

        lat_var = ds.createVariable("lat", "f4", ("lat",))
        lat_var.long_name = "latitude"
        lat_var.units = "degrees_north"
        lat_var[:] = LAT_VALUES

        lon_var = ds.createVariable("lon", "f4", ("lon",))
        lon_var.long_name = "longitude"
        lon_var.units = "degrees_east"
        lon_var[:] = LON_VALUES

        int_specs = [
            ("profile_count_total", "Number of Ma LUT profile rows mapped into each grid cell"),
            ("profile_count_corr", "Number of Ma LUT profile rows with valid corrected COT/CER"),
            ("orbit_count_total", "Number of orbit files contributing at least one row to each grid cell"),
            ("orbit_count_corr", "Number of orbit files contributing at least one corrected row to each grid cell"),
        ]
        for name, long_name in int_specs:
            var = create_int_var(ds, name, long_name)
            var[0, :, :] = data[name]

        float_specs = [
            ("correction_valid_fraction", "Fraction of LUT rows with valid corrected COT/CER", "1"),
            ("cot_ice_mean", "Mean TIC ice optical thickness from Ma LUT input", "1"),
            ("cot_liq_raw", "Mean raw MODIS liquid cloud optical thickness from Ma LUT input", "1"),
            ("cer_liq_raw", "Mean raw MODIS liquid cloud effective radius from Ma LUT input", "um"),
            ("cot_liq_corr", "Mean LUT-corrected MODIS liquid cloud optical thickness", "1"),
            ("cer_liq_corr", "Mean LUT-corrected MODIS liquid cloud effective radius", "um"),
            ("cot_liq_delta", "Corrected minus raw MODIS liquid cloud optical thickness", "1"),
            ("cer_liq_delta", "Corrected minus raw MODIS liquid cloud effective radius", "um"),
            ("lwp_raw", "LWP derived from raw MODIS liquid COT/CER", "g m-2"),
            ("lwp_corr", "LWP derived from LUT-corrected liquid COT/CER", "g m-2"),
            ("lwp_delta", "Corrected minus raw LWP", "g m-2"),
            ("albedo_raw", "Cloud albedo derived from raw MODIS liquid COT", "1"),
            ("albedo_corr", "Cloud albedo derived from corrected liquid COT", "1"),
            ("albedo_delta", "Corrected minus raw albedo", "1"),
            ("nd_raw_fad1p0", "Nd derived from raw MODIS liquid COT/CER, f_ad=1.0", "cm-3"),
            ("nd_raw_fad0p8", "Nd derived from raw MODIS liquid COT/CER, f_ad=0.8", "cm-3"),
            ("nd_corr_fad1p0", "Nd derived from corrected liquid COT/CER, f_ad=1.0", "cm-3"),
            ("nd_corr_fad0p8", "Nd derived from corrected liquid COT/CER, f_ad=0.8", "cm-3"),
            ("nd_delta_fad1p0", "Corrected minus raw Nd, f_ad=1.0", "cm-3"),
            ("nd_delta_fad0p8", "Corrected minus raw Nd, f_ad=0.8", "cm-3"),
        ]
        for name, long_name, units in float_specs:
            var = create_float_var(ds, name, long_name, units)
            var[0, :, :] = data[name]

        ds.title = "Daily 1-degree Ma LUT corrected TIC-LC aggregates"
        ds.summary = (
            "Aggregated from orbit-level Ma LUT CSV files. "
            "Each grid cell contains means of raw MODIS COT/CER, LUT-corrected COT/CER, "
            "and derived LWP/Nd/albedo from the corrected values."
        )
        ds.source_file_count = len(source_files)
        ds.source_files = "|".join(item.path.name for item in source_files)
        ds.processing_date = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        ds.grid_definition = "MODIS 1-degree grid: lat 89.5 -> -89.5, lon -179.5 -> 179.5"
        ds.lwp_formula = "LWP[g m^-2] = 5/9 * tau * re_um"
        ds.nd_formula = "Nd[m^-3] = alpha * sqrt(f_ad) * sqrt(tau) * re_m^(-2.5)"
        ds.nd_alpha = DEFAULT_ND_ALPHA
        ds.nd_max_cm3 = ND_MAX_CM3
        ds.albedo_formula = f"albedo = tau / (tau + {DEFAULT_GAMMA})"
        ds.note = (
            "Raw/corrected low-cloud COT/CER come from Ma LUT orbit CSVs. "
            "This product is profile-aggregated over the CALIPSO/CloudSat sample subset, "
            "not a direct rewrite of the original MYD08_D3 daily global L3 field."
        )


def build_daily_product(day: str, source_files: list[OrbitFile]) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    accumulators = {
        "cot_ice_mean": RunningGridAccumulator(GRID_SHAPE),
        "cot_liq_raw": RunningGridAccumulator(GRID_SHAPE),
        "cer_liq_raw": RunningGridAccumulator(GRID_SHAPE),
        "cot_liq_corr": RunningGridAccumulator(GRID_SHAPE),
        "cer_liq_corr": RunningGridAccumulator(GRID_SHAPE),
        "lwp_raw": RunningGridAccumulator(GRID_SHAPE),
        "lwp_corr": RunningGridAccumulator(GRID_SHAPE),
        "albedo_raw": RunningGridAccumulator(GRID_SHAPE),
        "albedo_corr": RunningGridAccumulator(GRID_SHAPE),
        "nd_raw_fad1p0": RunningGridAccumulator(GRID_SHAPE),
        "nd_raw_fad0p8": RunningGridAccumulator(GRID_SHAPE),
        "nd_corr_fad1p0": RunningGridAccumulator(GRID_SHAPE),
        "nd_corr_fad0p8": RunningGridAccumulator(GRID_SHAPE),
    }

    profile_count_total = np.zeros(GRID_SHAPE, dtype=np.int32)
    profile_count_corr = np.zeros(GRID_SHAPE, dtype=np.int32)
    orbit_count_total = np.zeros(GRID_SHAPE, dtype=np.int32)
    orbit_count_corr = np.zeros(GRID_SHAPE, dtype=np.int32)

    row_count_total = 0
    row_count_geo_valid = 0
    row_count_raw_valid = 0
    row_count_corr_valid = 0

    for item in source_files:
        arrays = read_orbit_csv(item.path)
        lat = arrays["lat"]
        lon = arrays["lon"]
        cot_ice = arrays["COT_ice"]
        cot_liq_raw = arrays["COT_liq"]
        cer_liq_raw = arrays["CER_liq"]
        cot_liq_corr = arrays["COT_liq_corr"]
        cer_liq_corr = arrays["CER_liq_corr"]

        row_count_total += lat.size

        row_idx, col_idx, geo_valid = modis_grid_indices(lat, lon)
        row_count_geo_valid += int(np.sum(geo_valid))

        raw_valid = geo_valid & np.isfinite(cot_liq_raw) & np.isfinite(cer_liq_raw)
        raw_valid &= cot_liq_raw > 0.0
        raw_valid &= cer_liq_raw > 0.0

        corr_valid = geo_valid & np.isfinite(cot_liq_corr) & np.isfinite(cer_liq_corr)
        corr_valid &= cot_liq_corr > 0.0
        corr_valid &= cer_liq_corr > 0.0

        ice_valid = geo_valid & np.isfinite(cot_ice) & (cot_ice > 0.0)

        row_count_raw_valid += int(np.sum(raw_valid))
        row_count_corr_valid += int(np.sum(corr_valid))

        if np.any(geo_valid):
            np.add.at(profile_count_total, (row_idx[geo_valid], col_idx[geo_valid]), 1)
            unique_total = np.unique(np.stack([row_idx[geo_valid], col_idx[geo_valid]], axis=1), axis=0)
            np.add.at(orbit_count_total, (unique_total[:, 0], unique_total[:, 1]), 1)

        if np.any(corr_valid):
            np.add.at(profile_count_corr, (row_idx[corr_valid], col_idx[corr_valid]), 1)
            unique_corr = np.unique(np.stack([row_idx[corr_valid], col_idx[corr_valid]], axis=1), axis=0)
            np.add.at(orbit_count_corr, (unique_corr[:, 0], unique_corr[:, 1]), 1)

        lwp_raw = calc_lwp_gm2(cot_liq_raw, cer_liq_raw)
        lwp_corr = calc_lwp_gm2(cot_liq_corr, cer_liq_corr)
        albedo_raw = calc_albedo(cot_liq_raw, DEFAULT_GAMMA)
        albedo_corr = calc_albedo(cot_liq_corr, DEFAULT_GAMMA)
        nd_raw_fad1p0 = calc_nd_cm3(cot_liq_raw, cer_liq_raw, DEFAULT_ND_ALPHA, 1.0, ND_MAX_CM3)
        nd_raw_fad0p8 = calc_nd_cm3(cot_liq_raw, cer_liq_raw, DEFAULT_ND_ALPHA, 0.8, ND_MAX_CM3)
        nd_corr_fad1p0 = calc_nd_cm3(cot_liq_corr, cer_liq_corr, DEFAULT_ND_ALPHA, 1.0, ND_MAX_CM3)
        nd_corr_fad0p8 = calc_nd_cm3(cot_liq_corr, cer_liq_corr, DEFAULT_ND_ALPHA, 0.8, ND_MAX_CM3)

        accumulators["cot_ice_mean"].update(row_idx, col_idx, cot_ice, ice_valid)
        accumulators["cot_liq_raw"].update(row_idx, col_idx, cot_liq_raw, raw_valid)
        accumulators["cer_liq_raw"].update(row_idx, col_idx, cer_liq_raw, raw_valid)
        accumulators["cot_liq_corr"].update(row_idx, col_idx, cot_liq_corr, corr_valid)
        accumulators["cer_liq_corr"].update(row_idx, col_idx, cer_liq_corr, corr_valid)
        accumulators["lwp_raw"].update(row_idx, col_idx, lwp_raw, raw_valid)
        accumulators["lwp_corr"].update(row_idx, col_idx, lwp_corr, corr_valid)
        accumulators["albedo_raw"].update(row_idx, col_idx, albedo_raw, raw_valid)
        accumulators["albedo_corr"].update(row_idx, col_idx, albedo_corr, corr_valid)
        accumulators["nd_raw_fad1p0"].update(row_idx, col_idx, nd_raw_fad1p0, raw_valid & np.isfinite(nd_raw_fad1p0))
        accumulators["nd_raw_fad0p8"].update(row_idx, col_idx, nd_raw_fad0p8, raw_valid & np.isfinite(nd_raw_fad0p8))
        accumulators["nd_corr_fad1p0"].update(row_idx, col_idx, nd_corr_fad1p0, corr_valid & np.isfinite(nd_corr_fad1p0))
        accumulators["nd_corr_fad0p8"].update(row_idx, col_idx, nd_corr_fad0p8, corr_valid & np.isfinite(nd_corr_fad0p8))

    finalized = {name: acc.finalize() for name, acc in accumulators.items()}
    finalized["profile_count_total"] = profile_count_total
    finalized["profile_count_corr"] = profile_count_corr
    finalized["orbit_count_total"] = orbit_count_total
    finalized["orbit_count_corr"] = orbit_count_corr

    corr_fraction = np.full(GRID_SHAPE, np.nan, dtype=np.float32)
    valid_total = profile_count_total > 0
    corr_fraction[valid_total] = (
        profile_count_corr[valid_total].astype(np.float32) / profile_count_total[valid_total].astype(np.float32)
    )
    finalized["correction_valid_fraction"] = corr_fraction

    finalized["cot_liq_delta"] = finalized["cot_liq_corr"] - finalized["cot_liq_raw"]
    finalized["cer_liq_delta"] = finalized["cer_liq_corr"] - finalized["cer_liq_raw"]
    finalized["lwp_delta"] = finalized["lwp_corr"] - finalized["lwp_raw"]
    finalized["albedo_delta"] = finalized["albedo_corr"] - finalized["albedo_raw"]
    finalized["nd_delta_fad1p0"] = finalized["nd_corr_fad1p0"] - finalized["nd_raw_fad1p0"]
    finalized["nd_delta_fad0p8"] = finalized["nd_corr_fad0p8"] - finalized["nd_raw_fad0p8"]

    summary = {
        "date": day,
        "year": int(day[:4]),
        "day_of_year": int(datetime.strptime(day, "%Y%m%d").strftime("%j")),
        "source_file_count": len(source_files),
        "row_count_total": row_count_total,
        "row_count_geo_valid": row_count_geo_valid,
        "row_count_raw_valid": row_count_raw_valid,
        "row_count_corr_valid": row_count_corr_valid,
        "grid_count_total": int(np.sum(profile_count_total > 0)),
        "grid_count_corr": int(np.sum(profile_count_corr > 0)),
        "profile_count_total_sum": int(np.sum(profile_count_total)),
        "profile_count_corr_sum": int(np.sum(profile_count_corr)),
        "cot_ice_mean_global": nanmean_or_nan(finalized["cot_ice_mean"]),
        "cot_liq_raw_mean_global": nanmean_or_nan(finalized["cot_liq_raw"]),
        "cer_liq_raw_mean_global": nanmean_or_nan(finalized["cer_liq_raw"]),
        "cot_liq_corr_mean_global": nanmean_or_nan(finalized["cot_liq_corr"]),
        "cer_liq_corr_mean_global": nanmean_or_nan(finalized["cer_liq_corr"]),
        "lwp_raw_mean_global": nanmean_or_nan(finalized["lwp_raw"]),
        "lwp_corr_mean_global": nanmean_or_nan(finalized["lwp_corr"]),
        "nd_raw_fad1p0_mean_global": nanmean_or_nan(finalized["nd_raw_fad1p0"]),
        "nd_corr_fad1p0_mean_global": nanmean_or_nan(finalized["nd_corr_fad1p0"]),
        "albedo_raw_mean_global": nanmean_or_nan(finalized["albedo_raw"]),
        "albedo_corr_mean_global": nanmean_or_nan(finalized["albedo_corr"]),
    }
    return finalized, summary


def write_summary_csv(rows: list[dict[str, object]], output_path: Path, overwrite: bool) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Summary CSV already exists: {output_path}")
    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main() -> int:
    args = parse_args()
    ensure_year_range(args.year_start, args.year_end)
    format_daily_filename("20070101", args.daily_filename_template)

    orbit_files = discover_orbit_files(args.ma_root, args.year_start, args.year_end)
    if not orbit_files:
        print("[ERROR] No Ma LUT orbit CSV files found.")
        return 1

    rows: list[dict[str, object]] = []
    grouped = group_by_date(orbit_files)

    for day, items in grouped.items():
        product, summary = build_daily_product(day, items)
        year_dir = args.output_root / day[:4]
        output_path = year_dir / format_daily_filename(day, args.daily_filename_template)
        write_daily_netcdf(output_path, day, items, product, args.overwrite)
        rows.append(summary)
        print(
            f"[MA-LUT] {day} -> files={summary['source_file_count']}, "
            f"rows={summary['row_count_total']}, corr_rows={summary['row_count_corr_valid']}, "
            f"grids={summary['grid_count_corr']}, output={output_path.name}"
        )

    summary_name = f"ma_lut_daily_1deg_summary_{args.year_start}_{args.year_end}.csv"
    write_summary_csv(rows, args.output_root / summary_name, args.overwrite)
    print(f"[DONE] wrote {len(rows)} daily files and summary CSV: {summary_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
