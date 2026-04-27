#!/usr/bin/env python
"""
Inspect one TIC-LC case against raw FLXHR/CWC layer bins for QA.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from active_product_utils import (
    cod_layer_stats,
    layer_indices_for_range,
    parse_day_from_any,
    profile_layer_stats,
    read_cwc_ro_fields,
    read_flxhr_fields,
    sanitize_fd_toa_incoming_solar,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect one TIC-LC case using raw active-product profile bins.")
    parser.add_argument("--case-csv", type=Path, required=True, help="TIC_LC_cases_YYYYMMDD.csv")
    parser.add_argument("--catalog", type=Path, required=True, help="Active product catalog CSV/Parquet")
    parser.add_argument("--orbit-key", type=str, required=True)
    parser.add_argument("--row-index", type=int, required=True)
    return parser.parse_args()


def read_catalog(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def format_layer(
    label: str,
    values: np.ndarray | None,
    heights_km: np.ndarray | None,
    base_km: float,
    top_km: float,
    *,
    stat_name: str,
) -> None:
    print(f"[{label}] target={base_km:.2f}-{top_km:.2f} km")
    if values is None or heights_km is None:
        print("  source missing")
        return
    cols = layer_indices_for_range(heights_km, base_km, top_km, values.size)
    print(f"  cols={cols}")
    if not cols:
        return
    selected_heights = np.asarray(heights_km[cols], dtype=np.float32)
    selected_values = np.asarray(values[cols], dtype=np.float32)
    print(f"  heights_km={selected_heights.tolist()}")
    print(f"  raw_values={selected_values.tolist()}")
    if stat_name == "cod":
        stats = cod_layer_stats(values, heights_km, base_km, top_km)
    else:
        stats = profile_layer_stats(values, heights_km, base_km, top_km, valid_min=0.0)
    print(f"  stats={stats}")


def main() -> None:
    args = parse_args()
    case_df = pd.read_csv(args.case_csv)
    matched = case_df[
        (case_df["orbit_key"] == args.orbit_key) & (case_df["row_index"].astype(int) == args.row_index)
    ]
    if matched.empty:
        raise KeyError(f"Case not found: orbit_key={args.orbit_key}, row_index={args.row_index}")
    case = matched.iloc[0]

    catalog = read_catalog(args.catalog)
    day_value = parse_day_from_any(str(case["date"])).strftime("%Y-%m-%d")
    orbit_df = catalog[(catalog["date"] == day_value) & (catalog["orbit_key"] == args.orbit_key)]
    if orbit_df.empty:
        raise KeyError(f"Orbit not found in catalog: date={day_value}, orbit_key={args.orbit_key}")
    orbit = orbit_df.iloc[0]

    print(f"date={case['date']}")
    print(f"orbit_key={args.orbit_key}")
    print(f"row_index={args.row_index}")
    print(f"pair_status={orbit['pair_status']}")
    print(f"lat={float(case['lat']):.3f}, lon={float(case['lon']):.3f}")

    flxhr = None
    if isinstance(orbit["flxhr_file"], str) and orbit["flxhr_file"]:
        flxhr = read_flxhr_fields(orbit["flxhr_file"])
        raw_sw_toa = float(flxhr["fd_toa_incoming_solar"][args.row_index])
        flxhr_sza = float(flxhr["solar_zenith_angle"][args.row_index])
        clean_sw_toa = sanitize_fd_toa_incoming_solar(raw_sw_toa, flxhr_sza)
        print(f"flxhr_file={orbit['flxhr_file']}")
        print(f"FLXHR_SW_TOA_raw={raw_sw_toa}")
        print(f"FLXHR_Solar_Zenith={flxhr_sza}")
        print(f"FLXHR_SW_TOA_sanitized={clean_sw_toa}")
    else:
        print("flxhr_file=<missing>")

    cwc = None
    if isinstance(orbit["cwc_ro_file"], str) and orbit["cwc_ro_file"]:
        cwc = read_cwc_ro_fields(orbit["cwc_ro_file"])
        print(f"cwc_ro_file={orbit['cwc_ro_file']}")
    else:
        print("cwc_ro_file=<missing>")

    tic_base_km = float(case["TIC_base_km"])
    tic_top_km = float(case["TIC_top_km"])
    lc_base_km = float(case["LC_base_km"])
    lc_top_km = float(case["LC_top_km"])

    format_layer(
        "TIC COD",
        None if flxhr is None else flxhr["cod_sw"][args.row_index],
        None if flxhr is None else flxhr["height_km"][args.row_index],
        tic_base_km,
        tic_top_km,
        stat_name="cod",
    )
    format_layer(
        "LC COD",
        None if flxhr is None else flxhr["cod_sw"][args.row_index],
        None if flxhr is None else flxhr["height_km"][args.row_index],
        lc_base_km,
        lc_top_km,
        stat_name="cod",
    )
    format_layer(
        "TIC CER",
        None if cwc is None else cwc["ro_ice_effective_radius"][args.row_index],
        None if cwc is None else cwc["height_km"][args.row_index],
        tic_base_km,
        tic_top_km,
        stat_name="cer",
    )
    format_layer(
        "LC CER",
        None if cwc is None else cwc["ro_liq_effective_radius"][args.row_index],
        None if cwc is None else cwc["height_km"][args.row_index],
        lc_base_km,
        lc_top_km,
        stat_name="cer",
    )


if __name__ == "__main__":
    main()
