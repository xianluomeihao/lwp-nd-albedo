#!/usr/bin/env python
"""
Audit one daily Ma LUT 1-degree product for tau-albedo monotonicity.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

from process_myd08_d3_l3 import DEFAULT_GAMMA, calc_albedo


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit one Ma LUT daily file for tau-albedo monotonicity.")
    parser.add_argument("--ma-daily", type=Path, default=None, help="Path to MA_LUT_YYYYMMDD_daily_1deg.nc")
    parser.add_argument(
        "--bias-daily",
        type=Path,
        default=None,
        help="Optional TIC_SWRF_bias_demo_YYYYMMDD_daily_1deg.nc to audit the bias-valid subset.",
    )
    parser.add_argument(
        "--ma-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_lut_daily_1deg"),
        help="Root directory containing MA_LUT_YYYYMMDD_daily_1deg.nc year folders.",
    )
    parser.add_argument(
        "--bias-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_swrf_bias_demo"),
        help="Root directory containing TIC_SWRF_bias_demo_YYYYMMDD_daily_1deg.nc year folders.",
    )
    parser.add_argument("--date-start", type=str, default=None, help="Optional YYYYMMDD start date for batch QA CSV mode.")
    parser.add_argument("--date-end", type=str, default=None, help="Optional YYYYMMDD end date for batch QA CSV mode.")
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=None,
        help="Optional batch-mode CSV path. When set, all available MA daily files in the date range are audited and written here.",
    )
    return parser.parse_args()


def read_ma_fields(path: Path) -> dict[str, np.ndarray]:
    with Dataset(path) as ds:
        return {
            "cot_liq_raw": np.asarray(ds.variables["cot_liq_raw"][0], dtype=np.float32),
            "cot_liq_corr": np.asarray(ds.variables["cot_liq_corr"][0], dtype=np.float32),
            "albedo_raw": np.asarray(ds.variables["albedo_raw"][0], dtype=np.float32),
            "albedo_corr": np.asarray(ds.variables["albedo_corr"][0], dtype=np.float32),
            "lat": np.asarray(ds.variables["lat"][:], dtype=np.float32),
            "lon": np.asarray(ds.variables["lon"][:], dtype=np.float32),
        }


def read_bias_valid_mask(path: Path) -> np.ndarray:
    with Dataset(path) as ds:
        return np.asarray(ds.variables["tic_swrf_bias_valid_mask"][0], dtype=np.uint8) == 1


def opposite_sign_monotonicity_mask(
    *,
    cot_raw: np.ndarray,
    cot_corr: np.ndarray,
    albedo_raw: np.ndarray,
    albedo_corr: np.ndarray,
) -> np.ndarray:
    finite = (
        np.isfinite(cot_raw)
        & np.isfinite(cot_corr)
        & np.isfinite(albedo_raw)
        & np.isfinite(albedo_corr)
    )
    tau_delta = cot_corr - cot_raw
    albedo_delta = albedo_corr - albedo_raw
    return finite & ((tau_delta * albedo_delta) < 0.0)


def albedo_alignment_stats(cot: np.ndarray, stored_albedo: np.ndarray) -> dict[str, float]:
    expected_albedo = calc_albedo(cot, DEFAULT_GAMMA)
    mask = np.isfinite(cot) & np.isfinite(stored_albedo) & np.isfinite(expected_albedo)
    if not np.any(mask):
        return {"grid_count": 0.0, "max_abs_diff": float("nan"), "mean_abs_diff": float("nan")}
    abs_diff = np.abs(stored_albedo[mask] - expected_albedo[mask])
    return {
        "grid_count": float(np.sum(mask)),
        "max_abs_diff": float(np.nanmax(abs_diff)),
        "mean_abs_diff": float(np.nanmean(abs_diff)),
    }


def summarize_subset(name: str, mask: np.ndarray, ma_fields: dict[str, np.ndarray]) -> list[str]:
    finite = (
        mask
        & np.isfinite(ma_fields["cot_liq_raw"])
        & np.isfinite(ma_fields["cot_liq_corr"])
        & np.isfinite(ma_fields["albedo_raw"])
        & np.isfinite(ma_fields["albedo_corr"])
    )
    violation = opposite_sign_monotonicity_mask(
        cot_raw=ma_fields["cot_liq_raw"],
        cot_corr=ma_fields["cot_liq_corr"],
        albedo_raw=ma_fields["albedo_raw"],
        albedo_corr=ma_fields["albedo_corr"],
    ) & mask
    raw_alignment = albedo_alignment_stats(ma_fields["cot_liq_raw"][mask], ma_fields["albedo_raw"][mask])
    corr_alignment = albedo_alignment_stats(ma_fields["cot_liq_corr"][mask], ma_fields["albedo_corr"][mask])

    lines = [
        f"[{name}] finite_grid_count={int(np.sum(finite))}",
        f"[{name}] opposite_sign_violation_count={int(np.sum(violation))}",
    ]
    if np.any(mask):
        lines.extend(
            [
                f"[{name}] mean_cot_raw={float(np.nanmean(ma_fields['cot_liq_raw'][mask])):.6f}",
                f"[{name}] mean_cot_corr={float(np.nanmean(ma_fields['cot_liq_corr'][mask])):.6f}",
                f"[{name}] mean_albedo_raw={float(np.nanmean(ma_fields['albedo_raw'][mask])):.6f}",
                f"[{name}] mean_albedo_corr={float(np.nanmean(ma_fields['albedo_corr'][mask])):.6f}",
                f"[{name}] raw_albedo_vs_albedo_of_mean_tau_max_abs_diff={raw_alignment['max_abs_diff']:.8f}",
                f"[{name}] raw_albedo_vs_albedo_of_mean_tau_mean_abs_diff={raw_alignment['mean_abs_diff']:.8f}",
                f"[{name}] corr_albedo_vs_albedo_of_mean_tau_max_abs_diff={corr_alignment['max_abs_diff']:.8f}",
                f"[{name}] corr_albedo_vs_albedo_of_mean_tau_mean_abs_diff={corr_alignment['mean_abs_diff']:.8f}",
            ]
        )
    return lines


def metrics_for_subset(mask: np.ndarray, ma_fields: dict[str, np.ndarray]) -> dict[str, float]:
    finite = (
        mask
        & np.isfinite(ma_fields["cot_liq_raw"])
        & np.isfinite(ma_fields["cot_liq_corr"])
        & np.isfinite(ma_fields["albedo_raw"])
        & np.isfinite(ma_fields["albedo_corr"])
    )
    violation = opposite_sign_monotonicity_mask(
        cot_raw=ma_fields["cot_liq_raw"],
        cot_corr=ma_fields["cot_liq_corr"],
        albedo_raw=ma_fields["albedo_raw"],
        albedo_corr=ma_fields["albedo_corr"],
    ) & mask
    raw_alignment = albedo_alignment_stats(ma_fields["cot_liq_raw"][mask], ma_fields["albedo_raw"][mask])
    corr_alignment = albedo_alignment_stats(ma_fields["cot_liq_corr"][mask], ma_fields["albedo_corr"][mask])
    out: dict[str, float] = {
        "finite_grid_count": float(np.sum(finite)),
        "opposite_sign_violation_count": float(np.sum(violation)),
        "raw_albedo_max_abs_diff": raw_alignment["max_abs_diff"],
        "raw_albedo_mean_abs_diff": raw_alignment["mean_abs_diff"],
        "corr_albedo_max_abs_diff": corr_alignment["max_abs_diff"],
        "corr_albedo_mean_abs_diff": corr_alignment["mean_abs_diff"],
    }
    if np.any(mask):
        out.update(
            {
                "mean_cot_raw": float(np.nanmean(ma_fields["cot_liq_raw"][mask])),
                "mean_cot_corr": float(np.nanmean(ma_fields["cot_liq_corr"][mask])),
                "mean_albedo_raw": float(np.nanmean(ma_fields["albedo_raw"][mask])),
                "mean_albedo_corr": float(np.nanmean(ma_fields["albedo_corr"][mask])),
            }
        )
    else:
        out.update(
            {
                "mean_cot_raw": float("nan"),
                "mean_cot_corr": float("nan"),
                "mean_albedo_raw": float("nan"),
                "mean_albedo_corr": float("nan"),
            }
        )
    return out


def derive_date_from_ma_daily_path(path: Path) -> str:
    stem = path.stem
    if not stem.startswith("MA_LUT_") or not stem.endswith("_daily_1deg"):
        raise ValueError(f"Unexpected MA daily file name: {path.name}")
    return stem[len("MA_LUT_") : len("MA_LUT_") + 8]


def bias_daily_path_for_date(bias_root: Path, day_token: str) -> Path:
    return bias_root / day_token[:4] / f"TIC_SWRF_bias_demo_{day_token}_daily_1deg.nc"


def audit_daily_row(ma_daily_path: Path, bias_daily_path: Path | None = None) -> dict[str, object]:
    ma_fields = read_ma_fields(ma_daily_path)
    day_token = derive_date_from_ma_daily_path(ma_daily_path)
    all_mask = np.ones_like(ma_fields["cot_liq_raw"], dtype=bool)
    row: dict[str, object] = {"date": day_token, "ma_daily_path": str(ma_daily_path)}
    if bias_daily_path is not None and bias_daily_path.exists():
        row["bias_daily_path"] = str(bias_daily_path)
        bias_mask = read_bias_valid_mask(bias_daily_path)
    else:
        row["bias_daily_path"] = ""
        bias_mask = None

    for prefix, metrics in [
        ("all", metrics_for_subset(all_mask, ma_fields)),
        ("bias", metrics_for_subset(bias_mask, ma_fields) if bias_mask is not None else {}),
    ]:
        for key, value in metrics.items():
            row[f"{prefix}_{key}"] = value
    return row


def write_qa_csv(rows: list[dict[str, object]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    for row in rows:
        for key in row.keys():
            if key not in fieldnames:
                fieldnames.append(key)
    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def iter_day_tokens(start_token: str, end_token: str) -> list[str]:
    current = date.fromisoformat(f"{start_token[:4]}-{start_token[4:6]}-{start_token[6:]}")
    end_day = date.fromisoformat(f"{end_token[:4]}-{end_token[4:6]}-{end_token[6:]}")
    tokens: list[str] = []
    while current <= end_day:
        tokens.append(current.strftime("%Y%m%d"))
        current += timedelta(days=1)
    return tokens


def main() -> int:
    args = parse_args()
    if args.output_csv is not None:
        if args.date_start is None or args.date_end is None:
            raise ValueError("Batch QA CSV mode requires --date-start and --date-end.")
        rows: list[dict[str, object]] = []
        for day_token in iter_day_tokens(args.date_start, args.date_end):
            ma_daily_path = args.ma_root / day_token[:4] / f"MA_LUT_{day_token}_daily_1deg.nc"
            if not ma_daily_path.exists():
                continue
            bias_daily = bias_daily_path_for_date(args.bias_root, day_token)
            rows.append(audit_daily_row(ma_daily_path, bias_daily if bias_daily.exists() else None))
        write_qa_csv(rows, args.output_csv)
        print(f"[DONE] Wrote QA CSV: {args.output_csv}")
        print(f"[DONE] Rows: {len(rows)}")
        return 0

    if args.ma_daily is None:
        raise ValueError("Single-day mode requires --ma-daily, or use --output-csv for batch QA mode.")

    ma_fields = read_ma_fields(args.ma_daily)
    all_mask = np.ones_like(ma_fields["cot_liq_raw"], dtype=bool)
    lines = [f"ma_daily={args.ma_daily}"]
    lines.extend(summarize_subset("all_finite_grids", all_mask, ma_fields))

    if args.bias_daily is not None:
        bias_mask = read_bias_valid_mask(args.bias_daily)
        lines.append(f"bias_daily={args.bias_daily}")
        lines.extend(summarize_subset("bias_valid_subset", bias_mask, ma_fields))

    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
