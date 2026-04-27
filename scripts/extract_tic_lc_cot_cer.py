#!/usr/bin/env python
"""
Stage E: extract TIC-LC optical and geometric properties into delivery CSVs.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from netCDF4 import Dataset

from active_product_utils import (
    DEFAULT_MODIS_SOURCE_ROOT,
    GRID_LAT,
    GRID_LON,
    cod_layer_stats,
    find_derived_netcdf,
    find_modis_source_hdf,
    nearest_layer_index_for_height,
    netcdf_time_slice,
    parse_day_from_any,
    parse_day_from_catalog_date,
    profile_layer_stats,
    read_cldclass_fields,
    read_cwc_ro_fields,
    read_flxhr_fields,
    read_modis_daily_source_fields,
    sanitize_fd_toa_incoming_solar,
)


DELIVERY_FIELDS = [
    "date",
    "orbit_key",
    "row_index",
    "lat",
    "lon",
    "grid_row",
    "grid_col",
    "grid_lat",
    "grid_lon",
    "TIC_top_km",
    "TIC_base_km",
    "TIC_COT",
    "TIC_COT_threshold",
    "TIC_COT_bin_count",
    "TIC_COT_valid_bin_count",
    "TIC_COT_positive_bin_count",
    "TIC_CER",
    "TIC_CER_bin_count",
    "TIC_CER_valid_bin_count",
    "TIC_phase",
    "TIC_type",
    "TIC_fraction",
    "LC_top_km",
    "LC_base_km",
    "LC_COT_active",
    "LC_COT_bin_count",
    "LC_COT_valid_bin_count",
    "LC_COT_positive_bin_count",
    "LC_CER_active",
    "LC_CER_bin_count",
    "LC_CER_valid_bin_count",
    "LC_phase",
    "LC_type",
    "LC_fraction",
    "LC_SW_down_allsky_top",
    "LC_SW_down_clear_top",
    "LC_SW_down_delta",
    "LC_SW_top_height_km",
    "LC_SW_top_layer_index",
    "MODIS_COT",
    "MODIS_CTP_hPa",
    "MODIS_CTH",
    "MODIS_CF",
    "MODIS_COT_LC",
    "MODIS_CER_LC",
    "MODIS_Solar_Zenith",
    "MODIS_Solar_Azimuth",
    "MODIS_Sensor_Zenith",
    "MODIS_Sensor_Azimuth",
    "DEM",
    "SW_TOA",
    "scene_type",
    "pair_status",
    "source_cldclass",
    "source_cwc_ro",
    "source_flxhr",
    "source_modis_subset",
    "qc_passed",
    "source_modis_daily_hdf",
]

MODIS_SOURCE_FIELDS = [
    "Cloud_Optical_Thickness_Combined_Mean",
    "Cloud_Top_Pressure_Day_Mean",
    "Cloud_Top_Height_Mean",
    "Cloud_Fraction_Day_Mean",
    "Solar_Zenith_Mean",
    "Solar_Azimuth_Mean",
    "Sensor_Zenith_Mean",
    "Sensor_Azimuth_Mean",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract TIC-LC COT/CER and MODIS context into delivery CSV.")
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument(
        "--case-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_lc_cases"),
    )
    parser.add_argument(
        "--subset-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_calipso_subset"),
    )
    parser.add_argument(
        "--derived-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_derived"),
    )
    parser.add_argument("--modis-source-root", type=Path, default=DEFAULT_MODIS_SOURCE_ROOT)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_delivery"),
    )
    parser.add_argument("--date-start", type=str, default=None, help="YYYYMMDD")
    parser.add_argument("--date-end", type=str, default=None, help="YYYYMMDD")
    parser.add_argument(
        "--qc-filter",
        dest="qc_filter",
        action="store_true",
        default=True,
        help="Only keep rows where qc_passed==1 (default). Use --no-qc-filter to write all rows.",
    )
    parser.add_argument(
        "--no-qc-filter",
        dest="qc_filter",
        action="store_false",
        help="Write all rows and retain qc_passed for auditing.",
    )
    parser.add_argument(
        "--include-incomplete",
        action="store_true",
        help="Include cases whose orbit is missing FLXHR or CWC-RO. Default is to skip incomplete pairs.",
    )
    parser.add_argument(
        "--tic-cot-max",
        type=float,
        default=3.0,
        help="Maximum TIC optical thickness allowed by strict delivery QC. Default 3.0.",
    )
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def read_catalog(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def choose_date_range(df: pd.DataFrame, date_start: str | None, date_end: str | None) -> tuple[date, date]:
    all_days = sorted(parse_day_from_catalog_date(value) for value in df["date"].unique())
    if not all_days:
        raise ValueError("Catalog is empty.")
    start_day = parse_day_from_any(date_start) if date_start else all_days[0]
    end_day = parse_day_from_any(date_end) if date_end else all_days[-1]
    return start_day, end_day


def write_delivery_csv(path: Path, rows: list[dict[str, object]], overwrite: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise FileExistsError(f"Output already exists: {path}")
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=DELIVERY_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def load_subset_arrays(path: Path) -> tuple[dict[str, np.ndarray], str]:
    arrays: dict[str, np.ndarray] = {}
    with Dataset(path) as ds:
        arrays["tau_1l"] = np.asarray(netcdf_time_slice(ds.variables["tau_1l"]), dtype=np.float32)
        arrays["re_1l"] = np.asarray(netcdf_time_slice(ds.variables["re_1l"]), dtype=np.float32)
        source_derived = getattr(ds, "source_derived", "")
    return arrays, source_derived


def compute_qc_passed(
    *,
    pair_status: str,
    cldclass_available: bool,
    flxhr_available: bool,
    cwc_available: bool,
    tic_cot_positive_bin_count: int,
    tic_cer_valid_bin_count: int,
    modis_cot_lc: float,
    modis_cer_lc: float,
    tic_cot: float,
    tic_cot_max: float,
) -> bool:
    modis_inputs_valid = (
        np.isfinite(modis_cot_lc)
        and np.isfinite(modis_cer_lc)
        and modis_cot_lc > 0.0
        and modis_cer_lc > 0.0
    )
    tic_is_thin = np.isfinite(tic_cot) and tic_cot > 0.0 and tic_cot <= tic_cot_max
    return bool(
        pair_status == "all_present"
        and cldclass_available
        and flxhr_available
        and cwc_available
        and tic_cot_positive_bin_count > 0
        and tic_cer_valid_bin_count > 0
        and modis_inputs_valid
        and tic_is_thin
    )


def scalar_at_index_or_nan(values: np.ndarray, index: int | None) -> float:
    if index is None or index < 0 or index >= values.size:
        return np.nan
    value = float(values[index])
    return value if np.isfinite(value) else np.nan


def main() -> None:
    args = parse_args()
    catalog = read_catalog(args.catalog)
    start_day, end_day = choose_date_range(catalog, args.date_start, args.date_end)
    catalog_by_day = {
        day_value: day_df.set_index("orbit_key", drop=False)
        for day_value, day_df in catalog.groupby("date")
    }
    warned_cldclass: set[str] = set()
    warned_flxhr: set[str] = set()
    warned_cwc: set[str] = set()

    for day in pd.date_range(start_day, end_day, freq="D"):
        day_date = day.date()
        day_value = day_date.strftime("%Y-%m-%d")
        cases_path = args.case_root / f"{day_date.year:04d}" / f"TIC_LC_cases_{day_date.strftime('%Y%m%d')}.csv"
        if not cases_path.exists():
            print(f"[DELIVERY] skip {day_date.isoformat()} (no case CSV)")
            continue
        case_df = pd.read_csv(cases_path)
        output_path = args.output_root / f"{day_date.year:04d}" / f"ma_delivery_{day_date.strftime('%Y%m%d')}.csv"
        if output_path.exists() and not args.overwrite:
            raise FileExistsError(f"Output already exists: {output_path}")

        subset_path = args.subset_root / f"{day_date.year:04d}" / f"MYD08_D3_A{day_date.strftime('%Y%j')}_calipso_subset.nc"
        if not subset_path.exists():
            subset_path = find_derived_netcdf(args.derived_root, day_date)
        subset_arrays, source_derived = load_subset_arrays(subset_path)
        modis_source_path = find_modis_source_hdf(args.modis_source_root, day_date)
        modis_fields = read_modis_daily_source_fields(modis_source_path, MODIS_SOURCE_FIELDS)

        orbit_table = catalog_by_day.get(day_value)
        if orbit_table is None:
            raise KeyError(f"Date not found in catalog: {day_value}")

        cldclass_cache: dict[str, dict[str, np.ndarray] | None] = {}
        flxhr_cache: dict[str, dict[str, np.ndarray] | None] = {}
        cwc_cache: dict[str, dict[str, np.ndarray] | None] = {}
        delivery_rows: list[dict[str, object]] = []

        for case in case_df.itertuples(index=False):
            orbit_record = orbit_table.loc[case.orbit_key]
            if orbit_record["pair_status"] != "all_present" and not args.include_incomplete:
                continue
            cldclass_file = orbit_record["cldclass_file"]
            cwc_file = orbit_record["cwc_ro_file"]
            flxhr_file = orbit_record["flxhr_file"]

            if cldclass_file not in cldclass_cache:
                try:
                    cldclass_cache[cldclass_file] = read_cldclass_fields(cldclass_file)
                except Exception as exc:
                    cldclass_cache[cldclass_file] = None
                    if cldclass_file not in warned_cldclass:
                        warned_cldclass.add(cldclass_file)
                        print(f"[WARN] unreadable CLDCLASS: {cldclass_file} -> {exc}")
            cldclass = cldclass_cache[cldclass_file]

            flxhr = None
            if isinstance(flxhr_file, str) and flxhr_file:
                if flxhr_file not in flxhr_cache:
                    try:
                        flxhr_cache[flxhr_file] = read_flxhr_fields(flxhr_file)
                    except Exception as exc:
                        flxhr_cache[flxhr_file] = None
                        if flxhr_file not in warned_flxhr:
                            warned_flxhr.add(flxhr_file)
                            print(f"[WARN] unreadable FLXHR: {flxhr_file} -> {exc}")
                flxhr = flxhr_cache[flxhr_file]

            cwc = None
            if isinstance(cwc_file, str) and cwc_file:
                if cwc_file not in cwc_cache:
                    try:
                        cwc_cache[cwc_file] = read_cwc_ro_fields(cwc_file)
                    except Exception as exc:
                        cwc_cache[cwc_file] = None
                        if cwc_file not in warned_cwc:
                            warned_cwc.add(cwc_file)
                            print(f"[WARN] unreadable CWC-RO: {cwc_file} -> {exc}")
                cwc = cwc_cache[cwc_file]

            row_index = int(case.row_index)
            grid_row = int(case.grid_row)
            grid_col = int(case.grid_col)

            tic_cot_stats = {
                "value": np.nan,
                "bin_count": 0,
                "valid_bin_count": 0,
                "positive_bin_count": 0,
            }
            lc_cot_stats = {
                "value": np.nan,
                "bin_count": 0,
                "valid_bin_count": 0,
                "positive_bin_count": 0,
            }
            sw_toa = np.nan
            lc_sw_allsky_top = np.nan
            lc_sw_clear_top = np.nan
            lc_sw_top_height_km = np.nan
            lc_sw_top_layer_index = -1
            if flxhr is not None:
                tic_cot_stats = cod_layer_stats(
                    flxhr["cod_sw"][row_index],
                    flxhr["height_km"][row_index],
                    float(case.TIC_base_km),
                    float(case.TIC_top_km),
                )
                lc_cot_stats = cod_layer_stats(
                    flxhr["cod_sw"][row_index],
                    flxhr["height_km"][row_index],
                    float(case.LC_base_km),
                    float(case.LC_top_km),
                )
                sw_toa = sanitize_fd_toa_incoming_solar(
                    flxhr["fd_toa_incoming_solar"][row_index],
                    flxhr["solar_zenith_angle"][row_index],
                )
                lc_top_layer_index = nearest_layer_index_for_height(
                    flxhr["height_km"][row_index],
                    float(case.LC_top_km),
                )
                if lc_top_layer_index is not None:
                    lc_sw_top_layer_index = lc_top_layer_index
                    lc_sw_top_height_km = float(flxhr["height_km"][row_index][lc_top_layer_index])
                    lc_sw_allsky_top = scalar_at_index_or_nan(flxhr["fd_sw"][row_index], lc_top_layer_index)
                    lc_sw_clear_top = scalar_at_index_or_nan(flxhr["fd_nc_sw"][row_index], lc_top_layer_index)

            tic_cer_stats = {
                "value": np.nan,
                "bin_count": 0,
                "valid_bin_count": 0,
            }
            lc_cer_stats = {
                "value": np.nan,
                "bin_count": 0,
                "valid_bin_count": 0,
            }
            if cwc is not None:
                tic_cer_stats = profile_layer_stats(
                    cwc["ro_ice_effective_radius"][row_index],
                    cwc["height_km"][row_index],
                    float(case.TIC_base_km),
                    float(case.TIC_top_km),
                    valid_min=0.0,
                )
                lc_cer_stats = profile_layer_stats(
                    cwc["ro_liq_effective_radius"][row_index],
                    cwc["height_km"][row_index],
                    float(case.LC_base_km),
                    float(case.LC_top_km),
                    valid_min=0.0,
                )

            modis_cot_lc = float(subset_arrays["tau_1l"][grid_row, grid_col])
            modis_cer_lc = float(subset_arrays["re_1l"][grid_row, grid_col])
            dem = np.nan
            if cldclass is not None:
                dem = float(cldclass["dem_elevation"][row_index])
                if dem <= -9000:
                    dem = np.nan

            qc_passed = int(
                compute_qc_passed(
                    pair_status=str(orbit_record["pair_status"]),
                    cldclass_available=cldclass is not None,
                    flxhr_available=flxhr is not None,
                    cwc_available=cwc is not None,
                    tic_cot_positive_bin_count=int(tic_cot_stats["positive_bin_count"]),
                    tic_cer_valid_bin_count=int(tic_cer_stats["valid_bin_count"]),
                    modis_cot_lc=modis_cot_lc,
                    modis_cer_lc=modis_cer_lc,
                    tic_cot=float(tic_cot_stats["value"]),
                    tic_cot_max=float(args.tic_cot_max),
                )
            )
            if args.qc_filter and qc_passed == 0:
                continue

            delivery_rows.append(
                {
                    "date": case.date,
                    "orbit_key": case.orbit_key,
                    "row_index": row_index,
                    "lat": float(case.lat),
                    "lon": float(case.lon),
                    "grid_row": grid_row,
                    "grid_col": grid_col,
                    "grid_lat": float(case.grid_lat),
                    "grid_lon": float(case.grid_lon),
                    "TIC_top_km": float(case.TIC_top_km),
                    "TIC_base_km": float(case.TIC_base_km),
                    "TIC_COT": tic_cot_stats["value"],
                    "TIC_COT_threshold": float(args.tic_cot_max),
                    "TIC_COT_bin_count": tic_cot_stats["bin_count"],
                    "TIC_COT_valid_bin_count": tic_cot_stats["valid_bin_count"],
                    "TIC_COT_positive_bin_count": tic_cot_stats["positive_bin_count"],
                    "TIC_CER": tic_cer_stats["value"],
                    "TIC_CER_bin_count": tic_cer_stats["bin_count"],
                    "TIC_CER_valid_bin_count": tic_cer_stats["valid_bin_count"],
                    "TIC_phase": int(case.TIC_phase),
                    "TIC_type": int(case.TIC_type),
                    "TIC_fraction": float(case.TIC_fraction),
                    "LC_top_km": float(case.LC_top_km),
                    "LC_base_km": float(case.LC_base_km),
                    "LC_COT_active": lc_cot_stats["value"],
                    "LC_COT_bin_count": lc_cot_stats["bin_count"],
                    "LC_COT_valid_bin_count": lc_cot_stats["valid_bin_count"],
                    "LC_COT_positive_bin_count": lc_cot_stats["positive_bin_count"],
                    "LC_CER_active": lc_cer_stats["value"],
                    "LC_CER_bin_count": lc_cer_stats["bin_count"],
                    "LC_CER_valid_bin_count": lc_cer_stats["valid_bin_count"],
                    "LC_phase": int(case.LC_phase),
                    "LC_type": int(case.LC_type),
                    "LC_fraction": float(case.LC_fraction),
                    "LC_SW_down_allsky_top": lc_sw_allsky_top,
                    "LC_SW_down_clear_top": lc_sw_clear_top,
                    "LC_SW_down_delta": (
                        lc_sw_allsky_top - lc_sw_clear_top
                        if np.isfinite(lc_sw_allsky_top) and np.isfinite(lc_sw_clear_top)
                        else np.nan
                    ),
                    "LC_SW_top_height_km": lc_sw_top_height_km,
                    "LC_SW_top_layer_index": lc_sw_top_layer_index,
                    "MODIS_COT": float(modis_fields["Cloud_Optical_Thickness_Combined_Mean"][grid_row, grid_col]),
                    "MODIS_CTP_hPa": float(modis_fields["Cloud_Top_Pressure_Day_Mean"][grid_row, grid_col]),
                    "MODIS_CTH": float(modis_fields["Cloud_Top_Height_Mean"][grid_row, grid_col]),
                    "MODIS_CF": float(modis_fields["Cloud_Fraction_Day_Mean"][grid_row, grid_col]),
                    "MODIS_COT_LC": modis_cot_lc,
                    "MODIS_CER_LC": modis_cer_lc,
                    "MODIS_Solar_Zenith": float(modis_fields["Solar_Zenith_Mean"][grid_row, grid_col]),
                    "MODIS_Solar_Azimuth": float(modis_fields["Solar_Azimuth_Mean"][grid_row, grid_col]),
                    "MODIS_Sensor_Zenith": float(modis_fields["Sensor_Zenith_Mean"][grid_row, grid_col]),
                    "MODIS_Sensor_Azimuth": float(modis_fields["Sensor_Azimuth_Mean"][grid_row, grid_col]),
                    "DEM": dem,
                    "SW_TOA": sw_toa,
                    "scene_type": "TIC-LC",
                    "pair_status": orbit_record["pair_status"],
                    "source_cldclass": cldclass_file,
                    "source_cwc_ro": cwc_file,
                    "source_flxhr": flxhr_file,
                    "source_modis_subset": str(subset_path),
                    "qc_passed": qc_passed,
                    "source_modis_daily_hdf": str(modis_source_path),
                }
            )

        if not delivery_rows:
            print(
                f"[DELIVERY] {day_date.isoformat()} -> row_count=0, skipped "
                f"(all cases filtered, likely all orbits missing_flxhr)"
            )
            continue
        write_delivery_csv(output_path, delivery_rows, overwrite=args.overwrite)
        print(
            f"[DELIVERY] {day_date.isoformat()} -> row_count={len(delivery_rows)}, "
            f"output={output_path.name}"
        )


if __name__ == "__main__":
    main()
