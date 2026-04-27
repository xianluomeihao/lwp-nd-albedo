#!/usr/bin/env python
"""
Compute a daily 1-degree TIC shortwave radiative-bias demo product.

Current demo definition:

    SW_in = S0 * (1 + 0.033 * cos(2*pi*doy/365)) * cos(SZA)
    TIC_SWRF_bias_demo = -SW_in * Low_Cloud_Fraction_1L * Albedo

The script computes raw and corrected versions using the albedo fields derived
from Ma LUT corrected low-cloud COT/CER, then writes their difference:

    delta = corrected - raw

This is a provisional TIC contamination shortwave-bias formulation intended for
2007 evaluation and reporting. It is not a replacement for the final
advisor-confirmed scientific forcing analysis.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

from active_product_utils import (
    DEFAULT_MODIS_SOURCE_ROOT,
    GRID_LAT,
    create_netcdf_with_coords,
    find_modis_source_hdf,
    netcdf_time_slice,
    parse_day_from_any,
    read_modis_daily_source_fields,
)


SOLAR_CONSTANT_WM2 = 1361.0
MODIS_SOURCE_FIELDS = [
    "Cloud_Retrieval_Fraction_1L_Liquid",
    "Solar_Zenith_Mean",
]
FLOAT_OUTPUT_SPECS = [
    ("correction_valid_fraction", "Fraction of LUT rows with valid corrected COT/CER", "1"),
    ("low_cloud_fraction_1l", "MODIS single-layer liquid retrieval fraction over the sampled grid", "1"),
    ("solar_zenith_deg", "MODIS daytime mean solar zenith angle over the sampled grid", "degree"),
    ("sw_incoming_toa", "Demo incoming TOA shortwave flux derived from solar zenith", "W m-2"),
    ("cot_liq_raw", "Raw MODIS liquid cloud optical thickness from Ma LUT daily aggregates", "1"),
    ("cot_liq_corr", "Corrected MODIS liquid cloud optical thickness from Ma LUT daily aggregates", "1"),
    ("lwp_raw", "LWP derived from raw MODIS liquid COT/CER", "g m-2"),
    ("lwp_corr", "LWP derived from corrected MODIS liquid COT/CER", "g m-2"),
    ("nd_raw_fad1p0", "Nd derived from raw MODIS liquid COT/CER, f_ad=1.0", "cm-3"),
    ("nd_corr_fad1p0", "Nd derived from corrected MODIS liquid COT/CER, f_ad=1.0", "cm-3"),
    ("albedo_raw", "Cloud albedo derived from raw MODIS liquid COT", "1"),
    ("albedo_corr", "Cloud albedo derived from corrected MODIS liquid COT", "1"),
    ("tic_swrf_bias_raw", "Demo TIC shortwave radiative bias using raw albedo", "W m-2"),
    ("tic_swrf_bias_corr", "Demo TIC shortwave radiative bias using corrected albedo", "W m-2"),
    ("tic_swrf_bias_delta", "Corrected minus raw TIC shortwave radiative bias", "W m-2"),
]
SUMMARY_COLUMNS = [
    "date",
    "year",
    "day_of_year",
    "source_ma_file",
    "source_modis_hdf",
    "grid_count_sampled",
    "grid_count_corr_valid",
    "grid_count_tic_swrf_bias_valid",
    "low_cloud_fraction_1l_mean_global",
    "low_cloud_fraction_1l_mean_area_weighted",
    "sw_incoming_toa_mean_global",
    "sw_incoming_toa_mean_area_weighted",
    "albedo_raw_mean_global",
    "albedo_raw_mean_area_weighted",
    "albedo_corr_mean_global",
    "albedo_corr_mean_area_weighted",
    "lwp_raw_mean_global",
    "lwp_raw_mean_area_weighted",
    "lwp_corr_mean_global",
    "lwp_corr_mean_area_weighted",
    "nd_raw_fad1p0_mean_global",
    "nd_raw_fad1p0_mean_area_weighted",
    "nd_corr_fad1p0_mean_global",
    "nd_corr_fad1p0_mean_area_weighted",
    "tic_swrf_bias_raw_mean_global",
    "tic_swrf_bias_corr_mean_global",
    "tic_swrf_bias_delta_mean_global",
    "tic_swrf_bias_raw_mean_area_weighted",
    "tic_swrf_bias_corr_mean_area_weighted",
    "tic_swrf_bias_delta_mean_area_weighted",
]
DUAL_MASK_SUMMARY_FIELDS = [
    "cot_liq_raw",
    "cot_liq_corr",
    "albedo_raw",
    "albedo_corr",
    "lwp_raw",
    "lwp_corr",
    "nd_raw_fad1p0",
    "nd_corr_fad1p0",
    "tic_swrf_bias_raw",
    "tic_swrf_bias_corr",
    "tic_swrf_bias_delta",
]
for _mask_name in ["bias_mask", "corr_mask"]:
    for _field_name in DUAL_MASK_SUMMARY_FIELDS:
        SUMMARY_COLUMNS.extend(
            [
                f"{_field_name}_mean_global_{_mask_name}",
                f"{_field_name}_mean_area_weighted_{_mask_name}",
            ]
        )
ANNUAL_FLOAT_VARS = [
    "low_cloud_fraction_1l",
    "sw_incoming_toa",
    "cot_liq_raw",
    "cot_liq_corr",
    "albedo_raw",
    "albedo_corr",
    "lwp_raw",
    "lwp_corr",
    "nd_raw_fad1p0",
    "nd_corr_fad1p0",
    "tic_swrf_bias_raw",
    "tic_swrf_bias_corr",
    "tic_swrf_bias_delta",
]


@dataclass(frozen=True)
class DayProcessingResult:
    day: date
    output_path: Path
    row: dict[str, object]
    annual_fields: dict[str, np.ndarray]
    sampled_mask: np.ndarray
    corr_valid_mask: np.ndarray
    valid_mask: np.ndarray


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compute daily 1-degree TIC shortwave bias demo products for Ma LUT corrected outputs."
    )
    parser.add_argument(
        "--ma-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_lut_daily_1deg"),
        help="Root directory containing daily Ma LUT corrected NetCDF files.",
    )
    parser.add_argument(
        "--modis-source-root",
        type=Path,
        default=DEFAULT_MODIS_SOURCE_ROOT,
        help="Root directory containing MYD08_D3 source HDF files.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_swrf_bias_demo"),
        help="Directory where daily and annual TIC shortwave bias demo products will be written.",
    )
    parser.add_argument("--date-start", type=str, required=True, help="Start date in YYYYMMDD format.")
    parser.add_argument("--date-end", type=str, default=None, help="Optional end date in YYYYMMDD format.")
    parser.add_argument(
        "--solar-constant",
        type=float,
        default=SOLAR_CONSTANT_WM2,
        help=f"Solar constant used in the demo forcing formula. Default {SOLAR_CONSTANT_WM2:.1f} W m-2.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing daily, annual, and summary outputs.")
    return parser.parse_args()


def iter_days(start_day: date, end_day: date) -> list[date]:
    if end_day < start_day:
        raise ValueError(f"date_end ({end_day.isoformat()}) must be >= date_start ({start_day.isoformat()}).")
    days: list[date] = []
    current = start_day
    while current <= end_day:
        days.append(current)
        current += timedelta(days=1)
    return days


def ma_daily_path(ma_root: Path, day: date) -> Path:
    return ma_root / f"{day.year:04d}" / f"MA_LUT_{day.strftime('%Y%m%d')}_daily_1deg.nc"


def read_ma_daily_fields(ma_path: Path) -> dict[str, np.ndarray]:
    with Dataset(ma_path) as ds:
        fields = {
            "profile_count_total": np.asarray(ds.variables["profile_count_total"][0], dtype=np.int32),
            "profile_count_corr": np.asarray(ds.variables["profile_count_corr"][0], dtype=np.int32),
            "correction_valid_fraction": np.asarray(ds.variables["correction_valid_fraction"][0], dtype=np.float32),
            "cot_liq_raw": np.asarray(ds.variables["cot_liq_raw"][0], dtype=np.float32),
            "cot_liq_corr": np.asarray(ds.variables["cot_liq_corr"][0], dtype=np.float32),
            "lwp_raw": np.asarray(ds.variables["lwp_raw"][0], dtype=np.float32),
            "lwp_corr": np.asarray(ds.variables["lwp_corr"][0], dtype=np.float32),
            "nd_raw_fad1p0": np.asarray(ds.variables["nd_raw_fad1p0"][0], dtype=np.float32),
            "nd_corr_fad1p0": np.asarray(ds.variables["nd_corr_fad1p0"][0], dtype=np.float32),
            "albedo_raw": np.asarray(ds.variables["albedo_raw"][0], dtype=np.float32),
            "albedo_corr": np.asarray(ds.variables["albedo_corr"][0], dtype=np.float32),
        }
    return fields


def calc_sw_incoming_from_sza(
    sza_deg: np.ndarray,
    day_of_year: int,
    solar_constant: float = SOLAR_CONSTANT_WM2,
) -> np.ndarray:
    sza_rad = np.deg2rad(np.asarray(sza_deg, dtype=np.float64))
    mu0 = np.cos(sza_rad)
    mu0[~np.isfinite(mu0)] = np.nan
    mu0[mu0 < 0.0] = 0.0
    earth_sun_factor = 1.0 + 0.033 * np.cos((2.0 * np.pi * day_of_year) / 365.0)
    sw = solar_constant * earth_sun_factor * mu0
    return sw.astype(np.float32)


def compute_tic_swrf_bias_fields(
    *,
    albedo_raw: np.ndarray,
    albedo_corr: np.ndarray,
    low_cloud_fraction_1l: np.ndarray,
    sza_deg: np.ndarray,
    day_of_year: int,
    solar_constant: float = SOLAR_CONSTANT_WM2,
) -> dict[str, np.ndarray]:
    sw_in = calc_sw_incoming_from_sza(sza_deg, day_of_year, solar_constant=solar_constant)
    valid = (
        np.isfinite(albedo_raw)
        & np.isfinite(albedo_corr)
        & np.isfinite(low_cloud_fraction_1l)
        & np.isfinite(sza_deg)
    )
    valid &= (albedo_raw >= 0.0) & (albedo_raw <= 1.0)
    valid &= (albedo_corr >= 0.0) & (albedo_corr <= 1.0)
    valid &= (low_cloud_fraction_1l >= 0.0) & (low_cloud_fraction_1l <= 1.0)
    valid &= sw_in > 0.0

    tic_swrf_bias_raw = np.full(albedo_raw.shape, np.nan, dtype=np.float32)
    tic_swrf_bias_corr = np.full(albedo_corr.shape, np.nan, dtype=np.float32)
    tic_swrf_bias_delta = np.full(albedo_corr.shape, np.nan, dtype=np.float32)

    direct_raw = -(sw_in * low_cloud_fraction_1l * albedo_raw).astype(np.float32)
    direct_corr = -(sw_in * low_cloud_fraction_1l * albedo_corr).astype(np.float32)

    tic_swrf_bias_raw[valid] = direct_raw[valid]
    tic_swrf_bias_corr[valid] = direct_corr[valid]
    tic_swrf_bias_delta[valid] = (direct_corr - direct_raw)[valid]

    return {
        "sw_incoming_toa": sw_in,
        "tic_swrf_bias_raw": tic_swrf_bias_raw,
        "tic_swrf_bias_corr": tic_swrf_bias_corr,
        "tic_swrf_bias_delta": tic_swrf_bias_delta,
        "valid_mask": valid.astype(bool),
    }


def mask_to_sampled(values: np.ndarray, sampled_mask: np.ndarray) -> np.ndarray:
    out = np.asarray(values, dtype=np.float32).copy()
    out[~sampled_mask] = np.nan
    return out


def area_weighted_nanmean(values: np.ndarray, lat_deg: np.ndarray) -> float:
    arr = np.asarray(values, dtype=np.float64)
    weights = np.cos(np.deg2rad(np.asarray(lat_deg, dtype=np.float64)))[:, None]
    weights_2d = np.broadcast_to(weights, arr.shape)
    valid = np.isfinite(arr)
    if not np.any(valid):
        return float("nan")
    weighted_sum = float(np.sum(arr[valid] * weights_2d[valid]))
    weight_total = float(np.sum(weights_2d[valid]))
    return weighted_sum / weight_total if weight_total > 0.0 else float("nan")


def nanmean_or_nan(values: np.ndarray) -> float:
    arr = np.asarray(values, dtype=np.float64)
    if not np.any(np.isfinite(arr)):
        return float("nan")
    return float(np.nanmean(arr))


def apply_summary_mask(values: np.ndarray, summary_mask: np.ndarray) -> np.ndarray:
    out = np.asarray(values, dtype=np.float32).copy()
    out[~summary_mask] = np.nan
    return out


def summary_stats_for_mask(values: np.ndarray, summary_mask: np.ndarray) -> tuple[float, float]:
    masked = apply_summary_mask(values, summary_mask)
    return nanmean_or_nan(masked), area_weighted_nanmean(masked, GRID_LAT)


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
        fill_value=np.int32(-9999),
    )
    var.long_name = long_name
    var.units = "1"
    var.coordinates = "time lat lon"
    return var


def create_mask_var(ds: Dataset, name: str, long_name: str) -> any:
    var = ds.createVariable(
        name,
        "u1",
        ("time", "lat", "lon"),
        zlib=True,
        complevel=4,
        shuffle=True,
        fill_value=np.uint8(255),
    )
    var.long_name = long_name
    var.flag_values = np.array([0, 1], dtype=np.uint8)
    var.flag_meanings = "false true"
    var.coordinates = "time lat lon"
    return var


def write_daily_output(
    *,
    output_path: Path,
    day: date,
    ma_path: Path,
    modis_source_path: Path,
    sampled_mask: np.ndarray,
    valid_mask: np.ndarray,
    fields: dict[str, np.ndarray],
    overwrite: bool,
) -> None:
    if output_path.exists() and not overwrite:
        return

    ds = create_netcdf_with_coords(
        output_path=output_path,
        day=day,
        title="Daily 1-degree TIC shortwave bias demo over Ma LUT corrected TIC-affected low clouds",
        summary=(
            "Demo TIC shortwave radiative bias computed from sampled-grid MODIS single-layer "
            "liquid retrieval fraction, solar zenith, and Ma LUT raw/corrected low-cloud albedo."
        ),
    )
    try:
        profile_total = create_int_var(ds, "profile_count_total", "Number of Ma LUT profile rows mapped into each grid cell")
        profile_corr = create_int_var(
            ds,
            "profile_count_corr",
            "Number of Ma LUT profile rows with valid corrected COT/CER in each grid cell",
        )
        sampled_var = create_mask_var(ds, "sampled_mask", "Grid cells sampled by Ma LUT corrected products")
        valid_var = create_mask_var(ds, "tic_swrf_bias_valid_mask", "Grid cells with valid TIC shortwave bias demo inputs")

        profile_total[0, :, :] = fields["profile_count_total"].astype(np.int32)
        profile_corr[0, :, :] = fields["profile_count_corr"].astype(np.int32)
        sampled_var[0, :, :] = sampled_mask.astype(np.uint8)
        valid_var[0, :, :] = valid_mask.astype(np.uint8)

        for name, long_name, units in FLOAT_OUTPUT_SPECS:
            var = create_float_var(ds, name, long_name, units)
            var[0, :, :] = fields[name]

        ds.source_ma_lut_daily = str(ma_path)
        ds.source_modis_daily_hdf = str(modis_source_path)
        ds.tic_swrf_bias_demo_formula = (
            "TIC_SWRF_bias_demo = -SW_incoming_TOA * Cloud_Retrieval_Fraction_1L_Liquid * Albedo"
        )
        ds.sw_incoming_formula = "SW_incoming_TOA = S0 * (1 + 0.033*cos(2*pi*doy/365)) * cos(Solar_Zenith)"
        ds.low_cloud_coverage_proxy = "Cloud_Retrieval_Fraction_1L_Liquid"
        ds.demo_notice = (
            "This output is a provisional TIC contamination shortwave-bias demo product for 2007 reporting. "
            "It is not the final advisor-confirmed scientific forcing definition."
        )
    finally:
        ds.close()


def build_summary_row(
    *,
    day: date,
    output_path: Path,
    ma_path: Path,
    modis_source_path: Path,
    sampled_mask: np.ndarray,
    corr_valid_mask: np.ndarray,
    valid_mask: np.ndarray,
    fields: dict[str, np.ndarray],
) -> dict[str, object]:
    row: dict[str, object] = {
        "date": day.strftime("%Y%m%d"),
        "year": day.year,
        "day_of_year": int(day.strftime("%j")),
        "source_ma_file": str(ma_path),
        "source_modis_hdf": str(modis_source_path),
        "grid_count_sampled": int(np.sum(sampled_mask)),
        "grid_count_corr_valid": int(np.sum(corr_valid_mask)),
        "grid_count_tic_swrf_bias_valid": int(np.sum(valid_mask)),
    }

    for name in [
        "low_cloud_fraction_1l",
        "sw_incoming_toa",
        "albedo_raw",
        "albedo_corr",
        "lwp_raw",
        "lwp_corr",
        "nd_raw_fad1p0",
        "nd_corr_fad1p0",
        "tic_swrf_bias_raw",
        "tic_swrf_bias_corr",
        "tic_swrf_bias_delta",
    ]:
        mean_global, mean_area_weighted = summary_stats_for_mask(fields[name], valid_mask)
        row[f"{name}_mean_global"] = mean_global
        row[f"{name}_mean_area_weighted"] = mean_area_weighted

    for mask_name, summary_mask in [("bias_mask", valid_mask), ("corr_mask", corr_valid_mask)]:
        for name in DUAL_MASK_SUMMARY_FIELDS:
            mean_global, mean_area_weighted = summary_stats_for_mask(fields[name], summary_mask)
            row[f"{name}_mean_global_{mask_name}"] = mean_global
            row[f"{name}_mean_area_weighted_{mask_name}"] = mean_area_weighted

    row["source_tic_swrf_bias_file"] = str(output_path)
    return row


def write_summary_csv(rows: list[dict[str, object]], summary_path: Path, overwrite: bool) -> None:
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    if summary_path.exists() and not overwrite:
        raise FileExistsError(f"Summary CSV already exists: {summary_path}")
    with summary_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["source_tic_swrf_bias_file", *SUMMARY_COLUMNS])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_annual_output(
    *,
    output_path: Path,
    title: str,
    summary: str,
    start_day: date,
    end_day: date,
    source_daily_files: list[Path],
    sampled_day_count: np.ndarray,
    corr_valid_day_count: np.ndarray,
    valid_day_count: np.ndarray,
    annual_fields: dict[str, np.ndarray],
    overwrite: bool,
) -> None:
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Annual output already exists: {output_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with Dataset(output_path, "w") as ds:
        ds.createDimension("time", 1)
        ds.createDimension("lat", GRID_LAT.size)
        ds.createDimension("lon", 360)

        time_var = ds.createVariable("time", "i4", ("time",))
        time_var.long_name = "dummy_time_index"
        time_var.units = "1"
        time_var[:] = [0]

        lat_var = ds.createVariable("lat", "f4", ("lat",))
        lat_var.long_name = "latitude"
        lat_var.units = "degrees_north"
        lat_var[:] = GRID_LAT.astype(np.float32)

        lon_var = ds.createVariable("lon", "f4", ("lon",))
        lon_var.long_name = "longitude"
        lon_var.units = "degrees_east"
        lon_var[:] = np.arange(-179.5, 180.0, 1.0, dtype=np.float32)

        sampled_var = create_int_var(ds, "sampled_day_count", "Number of sampled days contributing to each grid cell")
        corr_valid_var = create_int_var(
            ds,
            "corr_valid_day_count",
            "Number of corrected-albedo-valid days contributing to each grid cell",
        )
        valid_var = create_int_var(
            ds,
            "tic_swrf_bias_valid_day_count",
            "Number of valid TIC shortwave bias demo days contributing to each grid cell",
        )
        sampled_var[0, :, :] = sampled_day_count.astype(np.int32)
        corr_valid_var[0, :, :] = corr_valid_day_count.astype(np.int32)
        valid_var[0, :, :] = valid_day_count.astype(np.int32)

        for name in ANNUAL_FLOAT_VARS:
            units = "1"
            long_name = name
            for spec_name, spec_long_name, spec_units in FLOAT_OUTPUT_SPECS:
                if spec_name == name:
                    long_name = f"Annual mean {spec_long_name}"
                    units = spec_units
                    break
            var = create_float_var(ds, name, long_name, units)
            var[0, :, :] = annual_fields[name]

        ds.title = title
        ds.summary = summary
        ds.period_start = start_day.isoformat()
        ds.period_end = end_day.isoformat()
        ds.source_daily_files = "\n".join(str(path) for path in source_daily_files)
        ds.demo_notice = (
            "This annual product is derived from the provisional daily TIC shortwave bias demo definition. "
            "It is not the final advisor-confirmed scientific forcing analysis."
        )


def process_day(
    *,
    day: date,
    ma_root: Path,
    modis_source_root: Path,
    output_root: Path,
    solar_constant: float,
    overwrite: bool,
) -> DayProcessingResult | None:
    ma_path = ma_daily_path(ma_root, day)
    if not ma_path.exists():
        print(f"[WARN] Missing Ma LUT daily file for {day.isoformat()}: {ma_path}")
        return None

    modis_source_path = find_modis_source_hdf(modis_source_root, day)
    ma_fields = read_ma_daily_fields(ma_path)
    modis_fields = read_modis_daily_source_fields(modis_source_path, MODIS_SOURCE_FIELDS)

    sampled_mask = ma_fields["profile_count_total"] > 0
    corr_valid_mask = np.isfinite(ma_fields["albedo_corr"])
    bias = compute_tic_swrf_bias_fields(
        albedo_raw=ma_fields["albedo_raw"],
        albedo_corr=ma_fields["albedo_corr"],
        low_cloud_fraction_1l=modis_fields["Cloud_Retrieval_Fraction_1L_Liquid"].astype(np.float32),
        sza_deg=modis_fields["Solar_Zenith_Mean"].astype(np.float32),
        day_of_year=int(day.strftime("%j")),
        solar_constant=solar_constant,
    )

    daily_fields: dict[str, np.ndarray] = {
        "profile_count_total": ma_fields["profile_count_total"],
        "profile_count_corr": ma_fields["profile_count_corr"],
        "correction_valid_fraction": mask_to_sampled(ma_fields["correction_valid_fraction"], sampled_mask),
        "low_cloud_fraction_1l": mask_to_sampled(modis_fields["Cloud_Retrieval_Fraction_1L_Liquid"], sampled_mask),
        "solar_zenith_deg": mask_to_sampled(modis_fields["Solar_Zenith_Mean"], sampled_mask),
        "sw_incoming_toa": mask_to_sampled(bias["sw_incoming_toa"], sampled_mask),
        "cot_liq_raw": mask_to_sampled(ma_fields["cot_liq_raw"], sampled_mask),
        "cot_liq_corr": mask_to_sampled(ma_fields["cot_liq_corr"], sampled_mask),
        "lwp_raw": mask_to_sampled(ma_fields["lwp_raw"], sampled_mask),
        "lwp_corr": mask_to_sampled(ma_fields["lwp_corr"], sampled_mask),
        "nd_raw_fad1p0": mask_to_sampled(ma_fields["nd_raw_fad1p0"], sampled_mask),
        "nd_corr_fad1p0": mask_to_sampled(ma_fields["nd_corr_fad1p0"], sampled_mask),
        "albedo_raw": mask_to_sampled(ma_fields["albedo_raw"], sampled_mask),
        "albedo_corr": mask_to_sampled(ma_fields["albedo_corr"], sampled_mask),
        "tic_swrf_bias_raw": mask_to_sampled(bias["tic_swrf_bias_raw"], sampled_mask),
        "tic_swrf_bias_corr": mask_to_sampled(bias["tic_swrf_bias_corr"], sampled_mask),
        "tic_swrf_bias_delta": mask_to_sampled(bias["tic_swrf_bias_delta"], sampled_mask),
    }

    output_path = output_root / f"{day.year:04d}" / f"TIC_SWRF_bias_demo_{day.strftime('%Y%m%d')}_daily_1deg.nc"
    write_daily_output(
        output_path=output_path,
        day=day,
        ma_path=ma_path,
        modis_source_path=modis_source_path,
        sampled_mask=sampled_mask,
        valid_mask=bias["valid_mask"],
        fields={**daily_fields, **ma_fields},
        overwrite=overwrite,
    )

    row = build_summary_row(
        day=day,
        output_path=output_path,
        ma_path=ma_path,
        modis_source_path=modis_source_path,
        sampled_mask=sampled_mask,
        corr_valid_mask=corr_valid_mask,
        valid_mask=bias["valid_mask"],
        fields=daily_fields,
    )
    return DayProcessingResult(
        day=day,
        output_path=output_path,
        row=row,
        annual_fields={name: daily_fields[name] for name in ANNUAL_FLOAT_VARS},
        sampled_mask=sampled_mask,
        corr_valid_mask=corr_valid_mask,
        valid_mask=bias["valid_mask"],
    )


def main() -> int:
    args = parse_args()
    start_day = parse_day_from_any(args.date_start)
    end_day = parse_day_from_any(args.date_end or args.date_start)
    days = iter_days(start_day, end_day)

    output_root = args.output_root
    summary_path = output_root / f"tic_swrf_bias_demo_summary_{start_day.year}_{end_day.year}.csv"
    annual_path = output_root / f"TIC_SWRF_bias_demo_annual_mean_{start_day.year}_{end_day.year}.nc"

    rows: list[dict[str, object]] = []
    source_daily_files: list[Path] = []
    annual_accumulators = {name: RunningGridAccumulator((GRID_LAT.size, 360)) for name in ANNUAL_FLOAT_VARS}
    sampled_day_count = np.zeros((GRID_LAT.size, 360), dtype=np.int32)
    corr_valid_day_count = np.zeros((GRID_LAT.size, 360), dtype=np.int32)
    valid_day_count = np.zeros((GRID_LAT.size, 360), dtype=np.int32)

    processed_count = 0
    for day in days:
        result = process_day(
            day=day,
            ma_root=args.ma_root,
            modis_source_root=args.modis_source_root,
            output_root=output_root,
            solar_constant=args.solar_constant,
            overwrite=args.overwrite,
        )
        if result is None:
            continue

        rows.append(result.row)
        source_daily_files.append(result.output_path)
        sampled_day_count[result.sampled_mask] += 1
        corr_valid_day_count[result.corr_valid_mask] += 1
        valid_day_count[result.valid_mask] += 1
        for name, values in result.annual_fields.items():
            annual_accumulators[name].update(values)
        processed_count += 1
        print(
            f"[TIC_SWRF_BIAS] {day.isoformat()} -> sampled={int(np.sum(result.sampled_mask))}, "
            f"valid={int(np.sum(result.valid_mask))}, output={result.output_path.name}"
        )

    if not rows:
        raise RuntimeError("No daily TIC shortwave bias demo products were generated. Check inputs and date range.")

    write_summary_csv(rows, summary_path, overwrite=args.overwrite)
    write_annual_output(
        output_path=annual_path,
        title="Annual mean TIC shortwave bias demo over Ma LUT corrected TIC-affected low clouds",
        summary=(
            f"Annual mean of {processed_count} daily TIC shortwave bias demo products computed from Ma LUT corrected "
            "low-cloud albedo, MODIS single-layer liquid retrieval fraction, and MODIS daytime solar zenith."
        ),
        start_day=start_day,
        end_day=end_day,
        source_daily_files=source_daily_files,
        sampled_day_count=sampled_day_count,
        corr_valid_day_count=corr_valid_day_count,
        valid_day_count=valid_day_count,
        annual_fields={name: agg.finalize() for name, agg in annual_accumulators.items()},
        overwrite=args.overwrite,
    )
    print(f"[DONE] Summary CSV: {summary_path}")
    print(f"[DONE] Annual mean NetCDF: {annual_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
