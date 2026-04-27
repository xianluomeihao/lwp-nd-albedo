#!/usr/bin/env python
"""
Stage A: build a unified orbit-level index for active products.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from active_product_utils import (
    DEFAULT_CLDCLASS_ROOT,
    DEFAULT_CWC_RO_ROOT,
    DEFAULT_FLXHR_ROOT,
    build_active_product_records,
    iter_dates,
    parse_date_arg,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Index CloudSat / CALIPSO active products by orbit_key.")
    parser.add_argument("--cldclass-root", type=Path, default=DEFAULT_CLDCLASS_ROOT)
    parser.add_argument("--cwc-ro-root", type=Path, default=DEFAULT_CWC_RO_ROOT)
    parser.add_argument("--flxhr-root", type=Path, default=DEFAULT_FLXHR_ROOT)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\catalog"),
    )
    parser.add_argument("--year-start", type=int, default=2007)
    parser.add_argument("--year-end", type=int, default=2017)
    parser.add_argument("--date-start", type=str, default=None, help="YYYYMMDD")
    parser.add_argument("--date-end", type=str, default=None, help="YYYYMMDD")
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def build_date_range(args: argparse.Namespace) -> tuple[date, date]:
    start_default = date(args.year_start, 1, 1)
    end_default = date(args.year_end, 12, 31)
    start_day = parse_date_arg(args.date_start, start_default)
    end_day = parse_date_arg(args.date_end, end_default)
    if end_day < start_day:
        raise ValueError("date-end must be >= date-start")
    return start_day, end_day


def main() -> None:
    args = parse_args()
    start_day, end_day = build_date_range(args)
    rows: list[dict[str, object]] = []
    for day in iter_dates(start_day, end_day):
        records = build_active_product_records(
            day=day,
            cldclass_root=args.cldclass_root,
            cwc_ro_root=args.cwc_ro_root,
            flxhr_root=args.flxhr_root,
        )
        rows.extend(record.__dict__ for record in records)
        print(f"[INDEX] {day.isoformat()} -> {len(records)} orbit records")

    df = pd.DataFrame(rows)
    if df.empty:
        df = pd.DataFrame(
            columns=[
                "date",
                "year",
                "doy",
                "orbit_key",
                "cldclass_file",
                "cwc_ro_file",
                "flxhr_file",
                "pair_status",
            ]
        )

    args.output_root.mkdir(parents=True, exist_ok=True)
    suffix = f"{start_day.strftime('%Y%m%d')}_{end_day.strftime('%Y%m%d')}"
    csv_path = args.output_root / f"active_product_index_{suffix}.csv"
    parquet_path = args.output_root / f"active_product_index_{suffix}.parquet"
    if not args.overwrite:
        for path in (csv_path, parquet_path):
            if path.exists():
                raise FileExistsError(f"Output already exists: {path}")
    df.to_csv(csv_path, index=False, encoding="utf-8")
    df.to_parquet(parquet_path, index=False)
    print(f"[INDEX] wrote CSV: {csv_path}")
    print(f"[INDEX] wrote parquet: {parquet_path}")


if __name__ == "__main__":
    main()
