#!/usr/bin/env python
"""
Stage B: build daily 1-degree sampled masks from CLDCLASS profile locations.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from active_product_utils import (
    GRID_LAT,
    GRID_LON,
    create_netcdf_with_coords,
    iter_dates,
    modis_grid_indices,
    parse_day_from_any,
    parse_day_from_catalog_date,
    read_cldclass_fields,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build daily sampled masks from CLDCLASS latitude/longitude.")
    parser.add_argument(
        "--catalog",
        type=Path,
        required=True,
        help="CSV or parquet created by index_active_products.py",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\calipso_sampling_mask"),
    )
    parser.add_argument("--date-start", type=str, default=None, help="YYYYMMDD")
    parser.add_argument("--date-end", type=str, default=None, help="YYYYMMDD")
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


def accumulate_day_sample_counts(
    cldclass_df: pd.DataFrame,
) -> tuple[np.ndarray, int, list[str], list[str]]:
    sample_count = np.zeros((GRID_LAT.size, GRID_LON.size), dtype=np.int32)
    profile_count_total = 0
    used_orbits: list[str] = []
    skipped_orbits: list[str] = []

    for row in cldclass_df.itertuples(index=False):
        try:
            fields = read_cldclass_fields(row.cldclass_file)
        except Exception as exc:
            skipped_orbits.append(row.orbit_key)
            print(
                f"[WARN] skipped unreadable CLDCLASS orbit {row.orbit_key} "
                f"({row.cldclass_file}): {exc}"
            )
            continue
        row_idx, col_idx, valid = modis_grid_indices(fields["lat"], fields["lon"])
        profile_count_total += int(np.count_nonzero(valid))
        if np.any(valid):
            np.add.at(sample_count, (row_idx[valid], col_idx[valid]), 1)
        used_orbits.append(row.orbit_key)
    return sample_count, profile_count_total, used_orbits, skipped_orbits


def write_daily_mask(
    output_path: Path,
    day: date,
    sampled_mask: np.ndarray,
    sample_count: np.ndarray,
    source_file_count: int,
    profile_count_total: int,
    used_orbits: list[str],
    skipped_orbits: list[str],
) -> None:
    ds = create_netcdf_with_coords(
        output_path=output_path,
        day=day,
        title="CALIPSO / CloudSat daily sampled 1-degree mask",
        summary="Daily 1-degree sampled mask derived from CLDCLASS-LIDAR profile locations.",
    )
    try:
        mask_var = ds.createVariable("sampled_mask", "i1", ("time", "lat", "lon"), zlib=True, complevel=4)
        count_var = ds.createVariable("sample_count", "i4", ("time", "lat", "lon"), zlib=True, complevel=4)
        mask_var.long_name = "Daily sampled 1-degree mask"
        mask_var.units = "1"
        count_var.long_name = "Profile sample count per 1-degree cell"
        count_var.units = "count"
        mask_var[0, :, :] = sampled_mask.astype(np.int8)
        count_var[0, :, :] = sample_count.astype(np.int32)
        ds.source_file_count = int(source_file_count)
        ds.profile_count_total = int(profile_count_total)
        ds.grid_shape = f"{GRID_LAT.size}x{GRID_LON.size}"
        ds.orbit_keys = "|".join(used_orbits)
        ds.skipped_file_count = int(len(skipped_orbits))
        ds.skipped_orbit_keys = "|".join(skipped_orbits)
    finally:
        ds.close()


def main() -> None:
    args = parse_args()
    catalog = read_catalog(args.catalog)
    start_day, end_day = choose_date_range(catalog, args.date_start, args.date_end)
    catalog["date"] = catalog["date"].astype(str)

    for day in iter_dates(start_day, end_day):
        day_value = day.strftime("%Y-%m-%d")
        day_df = catalog[catalog["date"] == day_value].copy()
        output_path = args.output_root / f"{day.year:04d}" / f"CALIPSO_sampling_mask_{day.strftime('%Y%m%d')}.nc"
        if output_path.exists() and not args.overwrite:
            raise FileExistsError(f"Output already exists: {output_path}")

        cldclass_df = day_df[day_df["cldclass_file"].fillna("") != ""].copy()
        sample_count, profile_count_total, used_orbits, skipped_orbits = accumulate_day_sample_counts(cldclass_df)

        sampled_mask = (sample_count > 0).astype(np.int8)
        write_daily_mask(
            output_path=output_path,
            day=day,
            sampled_mask=sampled_mask,
            sample_count=sample_count,
            source_file_count=len(used_orbits),
            profile_count_total=profile_count_total,
            used_orbits=used_orbits,
            skipped_orbits=skipped_orbits,
        )
        if len(cldclass_df) == 0:
            reason = "no_cldclass_or_no_orbit"
        elif skipped_orbits:
            reason = "with_read_errors"
        else:
            reason = "normal"
        print(
            f"[MASK] {day.isoformat()} -> {output_path.name}, "
            f"sampled_grid_count={int(sampled_mask.sum())}, "
            f"profile_count_total={profile_count_total}, skipped_file_count={len(skipped_orbits)}, "
            f"reason={reason}"
        )


if __name__ == "__main__":
    main()
