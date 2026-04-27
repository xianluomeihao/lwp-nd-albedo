#!/usr/bin/env python
"""
Create review-ready summaries from daily and aggregated MYD08_D3 derived products.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Iterable

import numpy as np
from netCDF4 import Dataset


KEY_DAILY_COLUMNS = [
    "lwp_liquid_mean",
    "nd_liquid_fad1p0_mean",
    "nd_liquid_fad0p8_mean",
    "albedo_liquid_mean",
    "qc_valid_liquid_fraction",
    "lwp_1l_mean",
    "nd_1l_fad1p0_mean",
    "nd_1l_fad0p8_mean",
    "albedo_1l_mean",
    "qc_valid_1l_fraction",
]

ANNUAL_GRID_VARS = [
    "lwp_liquid",
    "nd_liquid_fad1p0",
    "nd_liquid_fad0p8",
    "albedo_liquid",
    "retrieval_fraction_liquid",
    "re_liquid",
    "tau_liquid",
    "lwp_1l",
    "nd_1l_fad1p0",
    "nd_1l_fad0p8",
    "albedo_1l",
    "retrieval_fraction_1l",
    "re_1l",
    "tau_1l",
    "qc_valid_liquid_fraction",
    "qc_valid_1l_fraction",
]


@dataclass(frozen=True)
class DailySummaryRow:
    date: str
    year: int
    month: int
    values: dict[str, float]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a review summary for MYD08_D3 derived outputs.")
    parser.add_argument(
        "--daily-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_derived"),
        help="Root directory containing daily derived NetCDF outputs.",
    )
    parser.add_argument(
        "--agg-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_aggregated"),
        help="Root directory containing aggregated outputs.",
    )
    parser.add_argument(
        "--year-start",
        type=int,
        default=2007,
        help="First year covered by the report.",
    )
    parser.add_argument(
        "--year-end",
        type=int,
        default=2017,
        help="Last year covered by the report.",
    )
    parser.add_argument(
        "--output-md",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_aggregated\review_summary_2007_2017.md"),
        help="Markdown output path.",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_aggregated\annual_global_means_2007_2017.csv"),
        help="Annual statistics CSV output path.",
    )
    return parser.parse_args()


def load_daily_summary(summary_csv: Path) -> list[DailySummaryRow]:
    rows: list[DailySummaryRow] = []
    with summary_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for raw in reader:
            values = {key: float(raw[key]) for key in KEY_DAILY_COLUMNS}
            rows.append(
                DailySummaryRow(
                    date=raw["date"],
                    year=int(raw["year"]),
                    month=int(raw["month"]),
                    values=values,
                )
            )
    return rows


def area_weights(lat: np.ndarray) -> np.ndarray:
    weights = np.cos(np.deg2rad(lat.astype(np.float64)))
    return np.clip(weights, 0.0, None)


def area_weighted_nanmean(arr: np.ndarray, lat: np.ndarray) -> float:
    arr = np.asarray(arr, dtype=np.float64)
    weights_1d = area_weights(lat)
    weights = np.broadcast_to(weights_1d[:, None], arr.shape)
    valid = np.isfinite(arr)
    if not np.any(valid):
        return float("nan")
    return float(np.sum(arr[valid] * weights[valid]) / np.sum(weights[valid]))


def collect_annual_stats(annual_root: Path, year_start: int, year_end: int, output_csv: Path) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    output_csv.parent.mkdir(parents=True, exist_ok=True)

    for year in range(year_start, year_end + 1):
        annual_path = annual_root / str(year) / f"MYD08_D3_derived_{year}_annual.nc"
        with Dataset(annual_path) as ds:
            lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
            record: dict[str, object] = {"year": year, "file": str(annual_path)}
            for name in ANNUAL_GRID_VARS:
                arr = np.asarray(ds.variables[name][0], dtype=np.float32)
                record[f"{name}_global_mean"] = area_weighted_nanmean(arr, lat)
            records.append(record)

    fieldnames = ["year", "file"] + [f"{name}_global_mean" for name in ANNUAL_GRID_VARS]
    with output_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow(record)

    return records


def stats_triplet(values: Iterable[float]) -> tuple[float, float, float]:
    vals = [float(v) for v in values if np.isfinite(v)]
    return (mean(vals), min(vals), max(vals))


def format_triplet(values: Iterable[float], digits: int = 3) -> str:
    avg, vmin, vmax = stats_triplet(values)
    return f"mean={avg:.{digits}f}, min={vmin:.{digits}f}, max={vmax:.{digits}f}"


def month_file_count(agg_root: Path, year_start: int, year_end: int) -> int:
    return sum(
        len(list((agg_root / "monthly" / str(year)).glob("*.nc")))
        for year in range(year_start, year_end + 1)
    )


def year_file_count(agg_root: Path, year_start: int, year_end: int) -> int:
    return sum(
        len(list((agg_root / "annual" / str(year)).glob("*.nc")))
        for year in range(year_start, year_end + 1)
    )


def read_processing_metadata(daily_root: Path) -> dict[str, object]:
    daily_files = sorted(daily_root.rglob("*_derived.nc"))
    sample = daily_files[0]
    with Dataset(sample) as ds:
        return {
            "sample_file": str(sample),
            "nd_alpha_default": getattr(ds, "nd_alpha_default", "unknown"),
            "nd_alpha_legacy": getattr(ds, "nd_alpha_legacy", "unknown"),
            "nd_alpha_note": getattr(ds, "nd_alpha_note", ""),
            "albedo_gamma": getattr(ds, "albedo_gamma", "unknown"),
            "qc_rule": getattr(ds, "qc_rule", ""),
            "note_l3_bias": getattr(ds, "note_l3_bias", ""),
        }


def build_markdown(
    daily_rows: list[DailySummaryRow],
    annual_records: list[dict[str, object]],
    metadata: dict[str, object],
    daily_root: Path,
    agg_root: Path,
    year_start: int,
    year_end: int,
) -> str:
    dates = [row.date for row in daily_rows]
    liquid_cov = [row.values["qc_valid_liquid_fraction"] for row in daily_rows]
    one_l_cov = [row.values["qc_valid_1l_fraction"] for row in daily_rows]

    annual_lwp = [rec["lwp_liquid_global_mean"] for rec in annual_records]
    annual_nd = [rec["nd_liquid_fad1p0_global_mean"] for rec in annual_records]
    annual_albedo = [rec["albedo_liquid_global_mean"] for rec in annual_records]
    annual_cov = [rec["qc_valid_liquid_fraction_global_mean"] for rec in annual_records]

    annual_lwp_1l = [rec["lwp_1l_global_mean"] for rec in annual_records]
    annual_nd_1l = [rec["nd_1l_fad1p0_global_mean"] for rec in annual_records]
    annual_albedo_1l = [rec["albedo_1l_global_mean"] for rec in annual_records]
    annual_cov_1l = [rec["qc_valid_1l_fraction_global_mean"] for rec in annual_records]

    lines = [
        "# MYD08_D3 Derived Product Review Summary",
        "",
        "## Coverage",
        "",
        f"- Period: {dates[0]} to {dates[-1]}",
        f"- Daily derived files: {len(daily_rows)}",
        f"- Monthly aggregated files: {month_file_count(agg_root, year_start, year_end)}",
        f"- Annual aggregated files: {year_file_count(agg_root, year_start, year_end)}",
        f"- Daily output root: `{daily_root}`",
        f"- Aggregated output root: `{agg_root}`",
        "",
        "## Processing Metadata",
        "",
        f"- Sample file: `{metadata['sample_file']}`",
        f"- Nd alpha default: `{metadata['nd_alpha_default']}`",
        f"- Nd alpha legacy: `{metadata['nd_alpha_legacy']}`",
        f"- Nd alpha note: {metadata['nd_alpha_note']}",
        f"- Albedo gamma: `{metadata['albedo_gamma']}`",
        f"- QC rule: {metadata['qc_rule']}",
        f"- L3 bias note: {metadata['note_l3_bias']}",
        "",
        "## Daily QA Overview",
        "",
        f"- Liquid QC valid fraction: {format_triplet(liquid_cov, digits=4)}",
        f"- 1L QC valid fraction: {format_triplet(one_l_cov, digits=4)}",
        f"- Daily liquid LWP mean: {format_triplet((row.values['lwp_liquid_mean'] for row in daily_rows), digits=3)}",
        f"- Daily liquid Nd mean (f_ad=1.0): {format_triplet((row.values['nd_liquid_fad1p0_mean'] for row in daily_rows), digits=3)}",
        f"- Daily liquid albedo mean: {format_triplet((row.values['albedo_liquid_mean'] for row in daily_rows), digits=4)}",
        f"- Daily 1L LWP mean: {format_triplet((row.values['lwp_1l_mean'] for row in daily_rows), digits=3)}",
        f"- Daily 1L Nd mean (f_ad=1.0): {format_triplet((row.values['nd_1l_fad1p0_mean'] for row in daily_rows), digits=3)}",
        f"- Daily 1L albedo mean: {format_triplet((row.values['albedo_1l_mean'] for row in daily_rows), digits=4)}",
        "",
        "## Annual Area-Weighted Global Means",
        "",
        f"- Liquid annual LWP: {format_triplet(annual_lwp, digits=3)}",
        f"- Liquid annual Nd (f_ad=1.0): {format_triplet(annual_nd, digits=3)}",
        f"- Liquid annual albedo: {format_triplet(annual_albedo, digits=4)}",
        f"- Liquid annual QC valid fraction: {format_triplet(annual_cov, digits=4)}",
        f"- 1L annual LWP: {format_triplet(annual_lwp_1l, digits=3)}",
        f"- 1L annual Nd (f_ad=1.0): {format_triplet(annual_nd_1l, digits=3)}",
        f"- 1L annual albedo: {format_triplet(annual_albedo_1l, digits=4)}",
        f"- 1L annual QC valid fraction: {format_triplet(annual_cov_1l, digits=4)}",
        "",
        "## Notes",
        "",
        "- Primary product uses standard liquid-cloud variables.",
        "- Single-layer liquid-cloud variables are retained as a comparison product.",
        "- Nd and albedo are derived fields; LWP is taken directly from the MODIS L3 cloud water path field after QC.",
        "- Aggregated annual means are area-weighted by cos(latitude).",
        "",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    args = parse_args()
    summary_csv = args.agg_root / f"qa_daily_summary_{args.year_start}_{args.year_end}.csv"
    daily_rows = load_daily_summary(summary_csv)
    annual_records = collect_annual_stats(
        annual_root=args.agg_root / "annual",
        year_start=args.year_start,
        year_end=args.year_end,
        output_csv=args.output_csv,
    )
    metadata = read_processing_metadata(args.daily_root)
    markdown = build_markdown(
        daily_rows=daily_rows,
        annual_records=annual_records,
        metadata=metadata,
        daily_root=args.daily_root,
        agg_root=args.agg_root,
        year_start=args.year_start,
        year_end=args.year_end,
    )
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.write_text(markdown, encoding="utf-8")
    print(f"Wrote {args.output_md}")
    print(f"Wrote {args.output_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
