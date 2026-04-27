#!/usr/bin/env python
"""
Rescale Stage E low-cloud shortwave columns in ma_delivery CSVs.

This is a repair utility for cases where FLXHR FD / FD_NC were decoded
with the wrong scale factor during Stage E extraction. It avoids rerunning
the expensive raw-HDF extraction by rewriting the existing delivery CSVs.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from tempfile import NamedTemporaryFile


TARGET_COLUMNS = (
    "LC_SW_down_allsky_top",
    "LC_SW_down_clear_top",
    "LC_SW_down_delta",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rescale LC shortwave columns in Stage E delivery CSVs.")
    parser.add_argument(
        "--input-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_delivery_with_lc_sw"),
        help="Root directory containing year subdirectories of ma_delivery_YYYYMMDD.csv files.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=None,
        help="Output root. Defaults to input root for in-place repair.",
    )
    parser.add_argument("--year-start", type=int, required=True, help="First year to update.")
    parser.add_argument("--year-end", type=int, required=True, help="Last year to update.")
    parser.add_argument(
        "--factor",
        type=float,
        default=10.0,
        help="Divide the three target columns by this factor. Default: 10.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Allow overwriting existing output files.")
    return parser.parse_args()


def rescale_value(value: str, factor: float) -> str:
    if value in {"", "nan", "NaN", "None", None}:
        return value
    try:
        number = float(value)
    except (TypeError, ValueError):
        return value
    if not math.isfinite(number):
        return value
    scaled = number / factor
    return format(scaled, ".15g")


def repair_file(input_path: Path, output_path: Path, factor: float, overwrite: bool) -> tuple[int, int]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and output_path.resolve() != input_path.resolve() and not overwrite:
        raise FileExistsError(f"Output already exists: {output_path}")

    with input_path.open("r", encoding="utf-8", newline="") as src:
        reader = csv.DictReader(src)
        if reader.fieldnames is None:
            raise ValueError(f"Missing header in {input_path}")
        rows = list(reader)
        fieldnames = list(reader.fieldnames)

    updated_rows = 0
    updated_values = 0
    for row in rows:
        row_changed = False
        for column in TARGET_COLUMNS:
            if column not in row:
                continue
            original = row[column]
            scaled = rescale_value(original, factor)
            if scaled != original:
                row[column] = scaled
                updated_values += 1
                row_changed = True
        if row_changed:
            updated_rows += 1

    if output_path.resolve() == input_path.resolve():
        with NamedTemporaryFile("w", encoding="utf-8", newline="", delete=False, dir=str(output_path.parent)) as tmp:
            writer = csv.DictWriter(tmp, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
            tmp_path = Path(tmp.name)
        tmp_path.replace(output_path)
    else:
        with output_path.open("w", encoding="utf-8", newline="") as dst:
            writer = csv.DictWriter(dst, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    return updated_rows, updated_values


def repair_tree(
    *,
    input_root: Path,
    output_root: Path,
    year_start: int,
    year_end: int,
    factor: float,
    overwrite: bool,
) -> None:
    if year_end < year_start:
        raise ValueError("year_end must be >= year_start")

    for year in range(year_start, year_end + 1):
        input_year_dir = input_root / f"{year:04d}"
        if not input_year_dir.exists():
            print(f"[RESCALE] skip {year} (missing directory)")
            continue
        output_year_dir = output_root / f"{year:04d}"
        for input_path in sorted(input_year_dir.glob("ma_delivery_*.csv")):
            output_path = output_year_dir / input_path.name
            rows, values = repair_file(
                input_path=input_path,
                output_path=output_path,
                factor=factor,
                overwrite=overwrite,
            )
            print(f"[RESCALE] {input_path.name} -> rows={rows} values={values}")


def main() -> int:
    args = parse_args()
    output_root = args.output_root or args.input_root
    repair_tree(
        input_root=args.input_root,
        output_root=output_root,
        year_start=args.year_start,
        year_end=args.year_end,
        factor=args.factor,
        overwrite=args.overwrite,
    )
    print(f"[DONE] rescaled LC shortwave columns under {output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
