#!/usr/bin/env python
"""
Stage C: subset daily derived MYD08 fields with the daily sampled mask.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

from active_product_utils import (
    DEFAULT_MODIS_DERIVED_ROOT,
    create_netcdf_with_coords,
    find_derived_netcdf,
    netcdf_time_slice,
    parse_day_from_any,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Apply daily sampled masks to derived MYD08 daily NetCDF files.")
    parser.add_argument(
        "--mask-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\calipso_sampling_mask"),
    )
    parser.add_argument("--derived-root", type=Path, default=DEFAULT_MODIS_DERIVED_ROOT)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_calipso_subset"),
    )
    parser.add_argument("--date-start", type=str, required=True, help="YYYYMMDD")
    parser.add_argument("--date-end", type=str, default=None, help="YYYYMMDD")
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    start_day = parse_day_from_any(args.date_start)
    end_day = parse_day_from_any(args.date_end or args.date_start)
    current = start_day
    while current <= end_day:
        mask_path = args.mask_root / f"{current.year:04d}" / f"CALIPSO_sampling_mask_{current.strftime('%Y%m%d')}.nc"
        derived_path = find_derived_netcdf(args.derived_root, current)
        output_path = args.output_root / f"{current.year:04d}" / f"MYD08_D3_A{current.strftime('%Y%j')}_calipso_subset.nc"
        if output_path.exists() and not args.overwrite:
            raise FileExistsError(f"Output already exists: {output_path}")
        if not mask_path.exists():
            raise FileNotFoundError(f"Mask not found: {mask_path}")

        with Dataset(mask_path) as mask_ds, Dataset(derived_path) as src:
            sampled_mask = np.asarray(mask_ds.variables["sampled_mask"][0], dtype=bool)
            sample_count = np.asarray(mask_ds.variables["sample_count"][0], dtype=np.int32)
            ds = create_netcdf_with_coords(
                output_path=output_path,
                day=current,
                title="MYD08 daily subset over active-product sampled region",
                summary="Derived MYD08 daily fields with unsampled cells masked out using the daily active-product mask.",
            )
            try:
                mask_var = ds.createVariable("sampled_mask", "i1", ("time", "lat", "lon"), zlib=True, complevel=4)
                count_var = ds.createVariable("sample_count", "i4", ("time", "lat", "lon"), zlib=True, complevel=4)
                mask_var[0, :, :] = sampled_mask.astype(np.int8)
                count_var[0, :, :] = sample_count
                mask_var.long_name = "Daily sampled 1-degree mask"
                count_var.long_name = "Profile sample count per 1-degree cell"
                ds.source_mask = str(mask_path)
                ds.source_derived = str(derived_path)

                for name, var in src.variables.items():
                    if name in {"time", "lat", "lon"}:
                        continue
                    if var.dimensions != ("time", "lat", "lon"):
                        continue
                    data = netcdf_time_slice(var)
                    if np.issubdtype(data.dtype, np.floating):
                        out_data = np.asarray(data, dtype=np.float32)
                        out_data[~sampled_mask] = np.nan
                        out_var = ds.createVariable(
                            name,
                            "f4",
                            ("time", "lat", "lon"),
                            zlib=True,
                            complevel=4,
                            fill_value=np.float32(np.nan),
                        )
                    else:
                        out_data = np.asarray(data, dtype=np.int16)
                        out_data[~sampled_mask] = 0
                        out_var = ds.createVariable(
                            name,
                            "i2",
                            ("time", "lat", "lon"),
                            zlib=True,
                            complevel=4,
                            fill_value=np.int16(0),
                        )
                    for attr_name in var.ncattrs():
                        if attr_name == "_FillValue":
                            continue
                        setattr(out_var, attr_name, getattr(var, attr_name))
                    out_var[0, :, :] = out_data
            finally:
                ds.close()

        print(f"[SUBSET] {current.isoformat()} -> {output_path.name}")
        current = current.fromordinal(current.toordinal() + 1)


if __name__ == "__main__":
    main()
