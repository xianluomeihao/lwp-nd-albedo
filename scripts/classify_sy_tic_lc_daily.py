#!/usr/bin/env python
"""
Stage D: classify TIC-LC scenes from CLDCLASS profiles and export daily cases.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from active_product_utils import (
    GRID_LAT,
    GRID_LON,
    classify_tic_lc_profile,
    create_netcdf_with_coords,
    grid_center_lat,
    grid_center_lon,
    modis_grid_index,
    parse_day_from_any,
    parse_day_from_catalog_date,
    read_cldclass_fields,
)


CASE_FIELDNAMES = [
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
    "TIC_phase",
    "TIC_type",
    "TIC_fraction",
    "TIC_layer_index",
    "LC_top_km",
    "LC_base_km",
    "LC_phase",
    "LC_type",
    "LC_fraction",
    "LC_layer_index",
    "valid_layer_count",
    "tic_layer_count",
    "scene_type",
    "source_cldclass",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Classify daily TIC-LC scenes from CLDCLASS-LIDAR.")
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument(
        "--output-mask-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_lc_mask"),
    )
    parser.add_argument(
        "--output-case-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_lc_cases"),
    )
    parser.add_argument("--date-start", type=str, default=None, help="YYYYMMDD")
    parser.add_argument("--date-end", type=str, default=None, help="YYYYMMDD")
    parser.add_argument("--include-nimbostratus", action="store_true")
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


def write_case_csv(path: Path, rows: list[dict[str, object]], overwrite: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise FileExistsError(f"Output already exists: {path}")
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CASE_FIELDNAMES)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_mask_netcdf(
    output_path: Path,
    day: date,
    tic_lc_mask: np.ndarray,
    tic_lc_profile_count: np.ndarray,
    source_file_count: int,
    case_count: int,
    skipped_orbits: list[str],
) -> None:
    ds = create_netcdf_with_coords(
        output_path=output_path,
        day=day,
        title="Daily TIC-LC 1-degree mask",
        summary="Daily 1-degree TIC-LC scene mask and profile count derived from CLDCLASS-LIDAR.",
    )
    try:
        mask_var = ds.createVariable("tic_lc_mask", "i1", ("time", "lat", "lon"), zlib=True, complevel=4)
        count_var = ds.createVariable("tic_lc_profile_count", "i4", ("time", "lat", "lon"), zlib=True, complevel=4)
        mask_var.long_name = "Daily TIC-LC mask"
        count_var.long_name = "Daily TIC-LC profile count"
        mask_var[0, :, :] = tic_lc_mask.astype(np.int8)
        count_var[0, :, :] = tic_lc_profile_count.astype(np.int32)
        ds.source_file_count = int(source_file_count)
        ds.case_count = int(case_count)
        ds.grid_shape = f"{GRID_LAT.size}x{GRID_LON.size}"
        ds.skipped_file_count = int(len(skipped_orbits))
        ds.skipped_orbit_keys = "|".join(skipped_orbits)
    finally:
        ds.close()


def accumulate_day_cases(
    day: date,
    day_df: pd.DataFrame,
    *,
    include_nimbostratus: bool,
) -> tuple[np.ndarray, list[dict[str, object]], list[str]]:
    tic_lc_profile_count = np.zeros((GRID_LAT.size, GRID_LON.size), dtype=np.int32)
    case_rows: list[dict[str, object]] = []
    skipped_orbits: list[str] = []

    for row in day_df.itertuples(index=False):
        try:
            fields = read_cldclass_fields(row.cldclass_file)
        except Exception as exc:
            skipped_orbits.append(row.orbit_key)
            print(
                f"[WARN] skipped unreadable CLDCLASS orbit {row.orbit_key} "
                f"({row.cldclass_file}): {exc}"
            )
            continue
        layer_type = fields["cloud_layer_type"]
        layer_top = fields["cloud_layer_top"]
        layer_base = fields["cloud_layer_base"]
        phase = fields["cloud_phase"]
        fraction = fields["cloud_fraction"]
        latitudes = np.asarray(fields["lat"], dtype=np.float32)
        longitudes = np.asarray(fields["lon"], dtype=np.float32)

        for profile_idx in range(layer_type.shape[0]):
            scene = classify_tic_lc_profile(
                layer_type_row=layer_type[profile_idx],
                layer_top_row=layer_top[profile_idx],
                layer_base_row=layer_base[profile_idx],
                phase_row=phase[profile_idx],
                fraction_row=fraction[profile_idx],
                include_nimbostratus=include_nimbostratus,
            )
            if scene is None:
                continue
            lat = float(latitudes[profile_idx])
            lon = float(longitudes[profile_idx])
            if not np.isfinite(lat) or not np.isfinite(lon):
                continue
            grid_row, grid_col = modis_grid_index(lat, lon)
            tic_lc_profile_count[grid_row, grid_col] += 1
            case_rows.append(
                {
                    "date": day.strftime("%Y%m%d"),
                    "orbit_key": row.orbit_key,
                    "row_index": profile_idx,
                    "lat": lat,
                    "lon": lon,
                    "grid_row": grid_row,
                    "grid_col": grid_col,
                    "grid_lat": grid_center_lat(grid_row),
                    "grid_lon": grid_center_lon(grid_col),
                    "TIC_top_km": scene["tic_top_km"],
                    "TIC_base_km": scene["tic_base_km"],
                    "TIC_phase": scene["tic_phase"],
                    "TIC_type": scene["tic_type"],
                    "TIC_fraction": scene["tic_fraction"],
                    "TIC_layer_index": scene["tic_idx"],
                    "LC_top_km": scene["lc_top_km"],
                    "LC_base_km": scene["lc_base_km"],
                    "LC_phase": scene["lc_phase"],
                    "LC_type": scene["lc_type"],
                    "LC_fraction": scene["lc_fraction"],
                    "LC_layer_index": scene["lc_idx"],
                    "valid_layer_count": scene["valid_layer_count"],
                    "tic_layer_count": scene["tic_layer_count"],
                    "scene_type": "TIC-LC",
                    "source_cldclass": row.cldclass_file,
                }
            )
    return tic_lc_profile_count, case_rows, skipped_orbits


def main() -> None:
    args = parse_args()
    catalog = read_catalog(args.catalog)
    catalog = catalog[catalog["cldclass_file"].fillna("") != ""].copy()
    start_day, end_day = choose_date_range(catalog, args.date_start, args.date_end)

    for day_value, day_df in catalog.groupby("date"):
        day = parse_day_from_catalog_date(day_value)
        if day < start_day or day > end_day:
            continue
        mask_path = args.output_mask_root / f"{day.year:04d}" / f"TIC_LC_mask_{day.strftime('%Y%m%d')}.nc"
        csv_path = args.output_case_root / f"{day.year:04d}" / f"TIC_LC_cases_{day.strftime('%Y%m%d')}.csv"
        if not args.overwrite:
            for path in (mask_path, csv_path):
                if path.exists():
                    raise FileExistsError(f"Output already exists: {path}")

        tic_lc_profile_count, case_rows, skipped_orbits = accumulate_day_cases(
            day,
            day_df,
            include_nimbostratus=args.include_nimbostratus,
        )

        tic_lc_mask = (tic_lc_profile_count > 0).astype(np.int8)
        write_mask_netcdf(
            output_path=mask_path,
            day=day,
            tic_lc_mask=tic_lc_mask,
            tic_lc_profile_count=tic_lc_profile_count,
            source_file_count=len(day_df),
            case_count=len(case_rows),
            skipped_orbits=skipped_orbits,
        )
        write_case_csv(csv_path, case_rows, overwrite=args.overwrite)
        print(
            f"[CLASSIFY] {day.isoformat()} -> case_count={len(case_rows)}, "
            f"grid_count={int(tic_lc_mask.sum())}, skipped_file_count={len(skipped_orbits)}"
        )


if __name__ == "__main__":
    main()
