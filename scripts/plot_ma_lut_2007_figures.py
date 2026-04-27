#!/usr/bin/env python
"""
Generate report-ready figures for 2007 Ma LUT corrected daily 1-degree products.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LogNorm, TwoSlopeNorm
from netCDF4 import Dataset

try:
    import cartopy.crs as ccrs
except ImportError:  # pragma: no cover
    ccrs = None


ROOT = Path(r"D:\pyproject\lwp-nd-albedo")
DAILY_ROOT = ROOT / "output" / "ma_lut_daily_1deg" / "2007"
SUMMARY_CSV = ROOT / "output" / "ma_lut_daily_1deg" / "ma_lut_daily_1deg_summary_2007_2007.csv"
FIG_ROOT = ROOT / "output" / "ma_lut_figures" / "2007"
YEAR = 2007

MAP_VARS = [
    "cot_liq_raw",
    "cot_liq_corr",
    "cer_liq_raw",
    "cer_liq_corr",
    "lwp_raw",
    "lwp_corr",
    "nd_raw_fad1p0",
    "nd_corr_fad1p0",
    "albedo_raw",
    "albedo_corr",
    "correction_valid_fraction",
]


class RunningGridMean:
    def __init__(self, shape: tuple[int, int]) -> None:
        self.sum = np.zeros(shape, dtype=np.float64)
        self.count = np.zeros(shape, dtype=np.int32)

    def update(self, arr: np.ndarray) -> None:
        valid = np.isfinite(arr)
        if not np.any(valid):
            return
        self.sum[valid] += arr[valid]
        self.count[valid] += 1

    def finalize(self) -> np.ndarray:
        out = np.full(self.sum.shape, np.nan, dtype=np.float32)
        valid = self.count > 0
        out[valid] = (self.sum[valid] / self.count[valid]).astype(np.float32)
        return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plot 2007 Ma LUT corrected report figures.")
    parser.add_argument(
        "--daily-root",
        type=Path,
        default=DAILY_ROOT,
        help="Directory containing MA_LUT_YYYYMMDD_daily_1deg.nc files.",
    )
    parser.add_argument(
        "--summary-csv",
        type=Path,
        default=SUMMARY_CSV,
        help="Summary CSV written by aggregate_ma_lut_daily_1deg.py.",
    )
    parser.add_argument(
        "--fig-root",
        type=Path,
        default=FIG_ROOT,
        help="Directory where PNG figures will be written.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing PNG figures.")
    return parser.parse_args()


def maybe_skip(path: Path, overwrite: bool) -> bool:
    return path.exists() and not overwrite


def nc_var_2d(ds: Dataset, name: str) -> np.ndarray:
    var = ds.variables[name]
    data = var[0] if getattr(var, "ndim", 0) == 3 else var[:]
    if np.ma.isMaskedArray(data):
        data = data.filled(np.nan)
    arr = np.asarray(data)
    fill_value = getattr(var, "_FillValue", None)
    if fill_value is not None:
        if np.issubdtype(arr.dtype, np.integer):
            arr = arr.astype(np.int32, copy=False)
            arr[arr == fill_value] = 0
        else:
            arr = arr.astype(np.float32, copy=False)
            arr[arr == fill_value] = np.nan
    return arr


def load_annual_aggregates(daily_root: Path) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    files = sorted(daily_root.glob("MA_LUT_*_daily_1deg.nc"))
    if not files:
        raise FileNotFoundError(f"No MA LUT daily files found under {daily_root}")

    with Dataset(files[0]) as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
        lon = np.asarray(ds.variables["lon"][:], dtype=np.float32)

    shape = (lat.size, lon.size)
    means = {name: RunningGridMean(shape) for name in MAP_VARS}
    corr_day_count = np.zeros(shape, dtype=np.int32)
    total_day_count = np.zeros(shape, dtype=np.int32)
    profile_count_corr_sum = np.zeros(shape, dtype=np.int32)
    profile_count_total_sum = np.zeros(shape, dtype=np.int32)

    for path in files:
        with Dataset(path) as ds:
            profile_total = nc_var_2d(ds, "profile_count_total").astype(np.int32)
            profile_corr = nc_var_2d(ds, "profile_count_corr").astype(np.int32)
            profile_count_total_sum += profile_total
            profile_count_corr_sum += profile_corr

            total_day_count += (profile_total > 0).astype(np.int32)
            corr_day_count += (profile_corr > 0).astype(np.int32)

            for name in MAP_VARS:
                means[name].update(nc_var_2d(ds, name).astype(np.float32))

    out = {name: agg.finalize() for name, agg in means.items()}
    out["corr_day_count"] = corr_day_count
    out["total_day_count"] = total_day_count
    out["profile_count_corr_sum"] = profile_count_corr_sum
    out["profile_count_total_sum"] = profile_count_total_sum
    return lat, lon, out


def geo_ax(fig: plt.Figure, code: int):
    if ccrs is not None:
        ax = fig.add_subplot(code, projection=ccrs.PlateCarree())
        ax.set_global()
        ax.coastlines(linewidth=0.45, color="#334155")
        return ax
    ax = fig.add_subplot(code)
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(alpha=0.25, linestyle="--")
    return ax


def panel_title(ax, title: str) -> None:
    ax.set_title(title, fontsize=12, pad=6)


def draw_map(ax, lon, lat, data, title, cmap="viridis", vmin=None, vmax=None, norm=None):
    kwargs = {"shading": "auto", "cmap": cmap}
    if norm is not None:
        kwargs["norm"] = norm
    else:
        kwargs["vmin"] = vmin
        kwargs["vmax"] = vmax
    if ccrs is not None:
        mesh = ax.pcolormesh(lon, lat, data, transform=ccrs.PlateCarree(), **kwargs)
    else:
        mesh = ax.pcolormesh(lon, lat, data, **kwargs)
    panel_title(ax, title)
    return mesh


def finish(fig: plt.Figure, out_path: Path, title: str) -> Path:
    try:
        fig.set_constrained_layout_pads(w_pad=0.04, h_pad=0.08, hspace=0.08, wspace=0.06)
    except Exception:
        pass
    fig.suptitle(title, fontsize=18, y=1.02)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=220, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)
    return out_path


def shared_limits(raw: np.ndarray, corr: np.ndarray, lower_q: float = 2.0, upper_q: float = 98.0) -> tuple[float, float]:
    values = np.concatenate([raw[np.isfinite(raw)], corr[np.isfinite(corr)]])
    if values.size == 0:
        return 0.0, 1.0
    return float(np.nanpercentile(values, lower_q)), float(np.nanpercentile(values, upper_q))


def delta_norm(delta: np.ndarray, percentile: float = 98.0) -> TwoSlopeNorm:
    vals = np.abs(delta[np.isfinite(delta)])
    vmax = float(np.nanpercentile(vals, percentile)) if vals.size else 1.0
    vmax = max(vmax, 1e-6)
    return TwoSlopeNorm(vmin=-vmax, vcenter=0.0, vmax=vmax)


def format_month_axis(ax) -> None:
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.grid(alpha=0.25, linestyle="--")


def plot_coverage_overview(
    fig_root: Path,
    overwrite: bool,
    lat: np.ndarray,
    lon: np.ndarray,
    annual: dict[str, np.ndarray],
    summary_df: pd.DataFrame,
) -> Path:
    out_path = fig_root / "ma_lut_2007_figure1_coverage_overview.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    fig = plt.figure(figsize=(16, 10), constrained_layout=True)
    ax1 = geo_ax(fig, 221)
    ax2 = geo_ax(fig, 222)
    ax3 = fig.add_subplot(223)
    ax4 = fig.add_subplot(224)

    m1 = draw_map(
        ax1,
        lon,
        lat,
        annual["corr_day_count"].astype(np.float32),
        "Annual corrected valid day count",
        cmap="YlGnBu",
        vmin=1,
        vmax=max(5, float(np.nanmax(annual["corr_day_count"]))),
    )
    prof = annual["profile_count_corr_sum"].astype(np.float32)
    prof[prof <= 0] = np.nan
    m2 = draw_map(
        ax2,
        lon,
        lat,
        prof,
        "Annual corrected profile count sum",
        cmap="YlOrRd",
        norm=LogNorm(vmin=1, vmax=max(2, float(np.nanmax(prof)))),
    )
    fig.colorbar(m1, ax=ax1, shrink=0.78, pad=0.02)
    fig.colorbar(m2, ax=ax2, shrink=0.78, pad=0.02)

    ax3.plot(summary_df["date"], summary_df["row_count_corr_valid"], color="#2563eb", linewidth=1.5)
    ax3.fill_between(summary_df["date"], summary_df["row_count_corr_valid"], color="#93c5fd", alpha=0.35)
    panel_title(ax3, "Daily corrected valid profile rows")
    ax3.set_ylabel("Rows")
    format_month_axis(ax3)

    ax4.bar(summary_df["date"], summary_df["grid_count_corr"], width=1.8, color="#10b981", alpha=0.8, label="Corrected grids")
    ax4.plot(summary_df["date"], summary_df["source_file_count"], color="#ef4444", linewidth=1.2, label="Source orbit files")
    panel_title(ax4, "Daily corrected grids and source orbit files")
    ax4.set_ylabel("Count")
    format_month_axis(ax4)
    ax4.legend(loc="upper right", frameon=False, fontsize=8)

    return finish(fig, out_path, "2007 Ma LUT Coverage And Sampling Overview")


def plot_cot_cer_maps(
    fig_root: Path,
    overwrite: bool,
    lat: np.ndarray,
    lon: np.ndarray,
    annual: dict[str, np.ndarray],
) -> Path:
    out_path = fig_root / "ma_lut_2007_figure2_cot_cer_maps.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    cot_raw = annual["cot_liq_raw"]
    cot_corr = annual["cot_liq_corr"]
    cot_delta = cot_corr - cot_raw
    cer_raw = annual["cer_liq_raw"]
    cer_corr = annual["cer_liq_corr"]
    cer_delta = cer_corr - cer_raw

    cot_vmin, cot_vmax = shared_limits(cot_raw, cot_corr)
    cer_vmin, cer_vmax = shared_limits(cer_raw, cer_corr)

    fig = plt.figure(figsize=(18, 10), constrained_layout=True)
    axes = [geo_ax(fig, code) for code in [231, 232, 233, 234, 235, 236]]

    m1 = draw_map(axes[0], lon, lat, cot_raw, "COT raw annual mean", cmap="YlGnBu", vmin=cot_vmin, vmax=cot_vmax)
    m2 = draw_map(axes[1], lon, lat, cot_corr, "COT corrected annual mean", cmap="YlGnBu", vmin=cot_vmin, vmax=cot_vmax)
    m3 = draw_map(axes[2], lon, lat, cot_delta, "COT corrected - raw", cmap="RdBu_r", norm=delta_norm(cot_delta))
    m4 = draw_map(axes[3], lon, lat, cer_raw, "CER raw annual mean", cmap="YlOrBr", vmin=cer_vmin, vmax=cer_vmax)
    m5 = draw_map(axes[4], lon, lat, cer_corr, "CER corrected annual mean", cmap="YlOrBr", vmin=cer_vmin, vmax=cer_vmax)
    m6 = draw_map(axes[5], lon, lat, cer_delta, "CER corrected - raw", cmap="RdBu_r", norm=delta_norm(cer_delta))

    for ax, mesh in zip(axes, [m1, m2, m3, m4, m5, m6]):
        fig.colorbar(mesh, ax=ax, shrink=0.78, pad=0.02)

    return finish(fig, out_path, "2007 Low-Cloud COT And CER: Raw Vs Corrected")


def plot_derived_maps(
    fig_root: Path,
    overwrite: bool,
    lat: np.ndarray,
    lon: np.ndarray,
    annual: dict[str, np.ndarray],
) -> Path:
    out_path = fig_root / "ma_lut_2007_figure3_lwp_nd_albedo_maps.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    lwp_raw = annual["lwp_raw"]
    lwp_corr = annual["lwp_corr"]
    lwp_delta = lwp_corr - lwp_raw
    nd_raw = annual["nd_raw_fad1p0"]
    nd_corr = annual["nd_corr_fad1p0"]
    nd_delta = nd_corr - nd_raw
    alb_raw = annual["albedo_raw"]
    alb_corr = annual["albedo_corr"]
    alb_delta = alb_corr - alb_raw

    lwp_vmin, lwp_vmax = shared_limits(lwp_raw, lwp_corr)
    nd_vmin, nd_vmax = shared_limits(nd_raw, nd_corr)
    alb_vmin, alb_vmax = shared_limits(alb_raw, alb_corr, 1.0, 99.0)

    fig = plt.figure(figsize=(18, 14), constrained_layout=True)
    axes = [geo_ax(fig, code) for code in [331, 332, 333, 334, 335, 336, 337, 338, 339]]

    meshes = [
        draw_map(axes[0], lon, lat, lwp_raw, "LWP raw annual mean", cmap="Blues", vmin=lwp_vmin, vmax=lwp_vmax),
        draw_map(axes[1], lon, lat, lwp_corr, "LWP corrected annual mean", cmap="Blues", vmin=lwp_vmin, vmax=lwp_vmax),
        draw_map(axes[2], lon, lat, lwp_delta, "LWP corrected - raw", cmap="RdBu_r", norm=delta_norm(lwp_delta)),
        draw_map(axes[3], lon, lat, nd_raw, "Nd raw annual mean (f_ad=1.0)", cmap="viridis", vmin=nd_vmin, vmax=nd_vmax),
        draw_map(axes[4], lon, lat, nd_corr, "Nd corrected annual mean (f_ad=1.0)", cmap="viridis", vmin=nd_vmin, vmax=nd_vmax),
        draw_map(axes[5], lon, lat, nd_delta, "Nd corrected - raw (f_ad=1.0)", cmap="RdBu_r", norm=delta_norm(nd_delta)),
        draw_map(axes[6], lon, lat, alb_raw, "Albedo raw annual mean", cmap="cividis", vmin=alb_vmin, vmax=alb_vmax),
        draw_map(axes[7], lon, lat, alb_corr, "Albedo corrected annual mean", cmap="cividis", vmin=alb_vmin, vmax=alb_vmax),
        draw_map(axes[8], lon, lat, alb_delta, "Albedo corrected - raw", cmap="RdBu_r", norm=delta_norm(alb_delta, percentile=99.0)),
    ]

    for ax, mesh in zip(axes, meshes):
        fig.colorbar(mesh, ax=ax, shrink=0.78, pad=0.02)

    return finish(fig, out_path, "2007 Derived LWP, Nd And Albedo: Raw Vs Corrected")


def plot_daily_timeseries(fig_root: Path, overwrite: bool, summary_df: pd.DataFrame) -> Path:
    out_path = fig_root / "ma_lut_2007_figure4_daily_timeseries.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    fig, axes = plt.subplots(3, 2, figsize=(17, 13), constrained_layout=True)
    axes = axes.ravel()

    pairs = [
        ("cot_liq_raw_mean_global", "cot_liq_corr_mean_global", "Daily mean COT", "COT"),
        ("cer_liq_raw_mean_global", "cer_liq_corr_mean_global", "Daily mean CER", "CER (um)"),
        ("lwp_raw_mean_global", "lwp_corr_mean_global", "Daily mean LWP", "LWP (g m-2)"),
        ("nd_raw_fad1p0_mean_global", "nd_corr_fad1p0_mean_global", "Daily mean Nd (f_ad=1.0)", "Nd (cm-3)"),
        ("albedo_raw_mean_global", "albedo_corr_mean_global", "Daily mean albedo", "Albedo"),
    ]

    for ax, (raw_key, corr_key, title, ylabel) in zip(axes[:5], pairs):
        ax.plot(summary_df["date"], summary_df[raw_key], color="#2563eb", linewidth=1.3, label="Raw")
        ax.plot(summary_df["date"], summary_df[corr_key], color="#dc2626", linewidth=1.3, label="Corrected")
        panel_title(ax, title)
        ax.set_ylabel(ylabel)
        format_month_axis(ax)
        ax.legend(loc="upper right", frameon=False, fontsize=8)

    ax = axes[5]
    ax.bar(summary_df["date"], summary_df["row_count_corr_valid"], width=1.8, color="#93c5fd", label="Corrected rows")
    ax.set_ylabel("Rows")
    ax2 = ax.twinx()
    ax2.plot(summary_df["date"], summary_df["grid_count_corr"], color="#16a34a", linewidth=1.3, label="Corrected grids")
    ax2.plot(summary_df["date"], summary_df["source_file_count"], color="#f97316", linewidth=1.1, label="Source files")
    panel_title(ax, "Daily sample volume")
    format_month_axis(ax)
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="upper right", frameon=False, fontsize=8)

    return finish(fig, out_path, "2007 Daily Raw Vs Corrected Time Series")


def plot_correction_valid_fraction(
    fig_root: Path,
    overwrite: bool,
    lat: np.ndarray,
    lon: np.ndarray,
    annual: dict[str, np.ndarray],
) -> Path:
    out_path = fig_root / "ma_lut_2007_figure5_correction_valid_fraction.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    corr_fraction = annual["correction_valid_fraction"].astype(np.float32)
    valid_count = np.sum(np.isfinite(corr_fraction), axis=1)
    zonal_sum = np.nansum(corr_fraction, axis=1)
    zonal_mean = np.full(lat.shape, np.nan, dtype=np.float32)
    has_valid = valid_count > 0
    zonal_mean[has_valid] = (zonal_sum[has_valid] / valid_count[has_valid]).astype(np.float32)
    valid = corr_fraction[np.isfinite(corr_fraction)]

    fig = plt.figure(figsize=(15, 9), constrained_layout=True)
    ax1 = geo_ax(fig, 221)
    ax2 = fig.add_subplot(222)
    ax3 = fig.add_subplot(223)

    m1 = draw_map(
        ax1,
        lon,
        lat,
        corr_fraction,
        "Annual mean correction_valid_fraction",
        cmap="magma",
        vmin=0.0,
        vmax=1.0,
    )
    fig.colorbar(m1, ax=ax1, shrink=0.78, pad=0.02)

    ax2.plot(zonal_mean, lat, color="#7c3aed", linewidth=1.8)
    ax2.set_xlabel("Mean correction_valid_fraction")
    ax2.set_ylabel("Latitude")
    ax2.set_xlim(0.0, 1.0)
    ax2.grid(alpha=0.25, linestyle="--")
    panel_title(ax2, "Zonal mean valid-fraction profile")

    ax3.hist(valid, bins=np.linspace(0.0, 1.0, 31), color="#f59e0b", edgecolor="white")
    ax3.set_xlabel("correction_valid_fraction")
    ax3.set_ylabel("Grid count")
    ax3.grid(alpha=0.25, linestyle="--")
    panel_title(ax3, "Distribution across valid grids")

    return finish(fig, out_path, "2007 Correction Valid Fraction")


def main() -> int:
    args = parse_args()
    args.fig_root.mkdir(parents=True, exist_ok=True)

    summary_df = pd.read_csv(args.summary_csv)
    summary_df["date"] = pd.to_datetime(summary_df["date"], format="%Y%m%d")
    summary_df = summary_df.sort_values("date").reset_index(drop=True)

    lat, lon, annual = load_annual_aggregates(args.daily_root)

    outputs = [
        plot_coverage_overview(args.fig_root, args.overwrite, lat, lon, annual, summary_df),
        plot_cot_cer_maps(args.fig_root, args.overwrite, lat, lon, annual),
        plot_derived_maps(args.fig_root, args.overwrite, lat, lon, annual),
        plot_daily_timeseries(args.fig_root, args.overwrite, summary_df),
        plot_correction_valid_fraction(args.fig_root, args.overwrite, lat, lon, annual),
    ]

    print("[DONE] Generated figures:")
    for path in outputs:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
