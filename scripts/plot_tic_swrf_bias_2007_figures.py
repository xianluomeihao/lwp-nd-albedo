#!/usr/bin/env python
"""
Generate report-ready figures for the 2007 TIC shortwave bias demo products.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import TwoSlopeNorm
from netCDF4 import Dataset

try:
    import cartopy.crs as ccrs
except ImportError:  # pragma: no cover
    ccrs = None


ROOT = Path(r"D:\pyproject\lwp-nd-albedo")
SUMMARY_CSV = ROOT / "output" / "tic_swrf_bias_demo" / "tic_swrf_bias_demo_summary_2007_2007.csv"
ANNUAL_NC = ROOT / "output" / "tic_swrf_bias_demo" / "TIC_SWRF_bias_demo_annual_mean_2007_2007.nc"
FIG_ROOT = ROOT / "output" / "tic_swrf_bias_demo_figures" / "2007"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plot 2007 TIC shortwave bias demo figures.")
    parser.add_argument("--summary-csv", type=Path, default=SUMMARY_CSV, help="TIC shortwave bias demo summary CSV.")
    parser.add_argument("--annual-nc", type=Path, default=ANNUAL_NC, help="Annual mean TIC shortwave bias demo NetCDF.")
    parser.add_argument("--fig-root", type=Path, default=FIG_ROOT, help="Directory where PNG figures will be written.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing output figures.")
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


def load_annual_fields(path: Path) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    with Dataset(path) as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
        lon = np.asarray(ds.variables["lon"][:], dtype=np.float32)
        fields = {
            name: nc_var_2d(ds, name).astype(np.float32)
            for name in [
                "sampled_day_count",
                "corr_valid_day_count",
                "tic_swrf_bias_valid_day_count",
                "low_cloud_fraction_1l",
                "sw_incoming_toa",
                "albedo_raw",
                "albedo_corr",
                "lwp_raw",
                "lwp_corr",
                "nd_raw_fad1p0",
                "nd_corr_fad1p0",
                "tic_swrf_bias_raw",
                "tic_swrf_bias_corr",
                "tic_swrf_bias_delta",
            ]
        }
    return lat, lon, fields


def safe_ratio(numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
    num = np.asarray(numerator, dtype=np.float32)
    den = np.asarray(denominator, dtype=np.float32)
    out = np.full(num.shape, np.nan, dtype=np.float32)
    valid = np.isfinite(num) & np.isfinite(den) & (den != 0.0)
    out[valid] = num[valid] / den[valid]
    return out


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


def summary_mean_column(df: pd.DataFrame, name: str, mask_name: str = "bias_mask") -> pd.Series:
    explicit_name = f"{name}_mean_global_{mask_name}"
    if explicit_name in df.columns:
        return df[explicit_name]
    legacy_name = f"{name}_mean_global"
    if legacy_name in df.columns:
        return df[legacy_name]
    raise KeyError(f"Missing summary column for {name} ({mask_name})")


def zonal_nanmean_by_lat(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=np.float32)
    if arr.ndim != 2:
        raise ValueError(f"Expected 2D lat/lon array, got shape={arr.shape}")
    out = np.full(arr.shape[0], np.nan, dtype=np.float32)
    valid = np.isfinite(arr)
    rows = np.any(valid, axis=1)
    out[rows] = np.nanmean(arr[rows], axis=1).astype(np.float32)
    return out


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


def format_month_axis(ax) -> None:
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.grid(alpha=0.25, linestyle="--")


def scatter_with_fit(ax, x: np.ndarray, y: np.ndarray, title: str, xlabel: str, ylabel: str, color: str) -> None:
    mask = np.isfinite(x) & np.isfinite(y)
    x_valid = x[mask]
    y_valid = y[mask]
    ax.scatter(x_valid, y_valid, s=20, alpha=0.72, color=color, edgecolors="none")
    if x_valid.size >= 2 and np.nanstd(x_valid) > 0:
        coef = np.polyfit(x_valid, y_valid, 1)
        xs = np.linspace(float(np.nanmin(x_valid)), float(np.nanmax(x_valid)), 200)
        ax.plot(xs, coef[0] * xs + coef[1], color="#111827", linewidth=1.4)
        corr = float(np.corrcoef(x_valid, y_valid)[0, 1])
        ax.text(
            0.03,
            0.96,
            f"n={x_valid.size}\nr={corr:.3f}",
            transform=ax.transAxes,
            va="top",
            ha="left",
            fontsize=9,
            bbox={"facecolor": "white", "edgecolor": "#cbd5e1", "alpha": 0.85},
        )
    panel_title(ax, title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.25, linestyle="--")


def plot_sampling_overview(
    fig_root: Path,
    overwrite: bool,
    lat: np.ndarray,
    lon: np.ndarray,
    annual: dict[str, np.ndarray],
    summary_df: pd.DataFrame,
) -> Path:
    out_path = fig_root / "tic_swrf_bias_demo_2007_figure1_sampling_qc_overview.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    bias_valid_ratio = safe_ratio(
        summary_df["grid_count_tic_swrf_bias_valid"].to_numpy(dtype=np.float32),
        summary_df["grid_count_sampled"].to_numpy(dtype=np.float32),
    )
    corr_valid_ratio = safe_ratio(
        summary_df["grid_count_corr_valid"].to_numpy(dtype=np.float32),
        summary_df["grid_count_sampled"].to_numpy(dtype=np.float32),
    )
    bias_over_corr_ratio = safe_ratio(
        summary_df["grid_count_tic_swrf_bias_valid"].to_numpy(dtype=np.float32),
        summary_df["grid_count_corr_valid"].to_numpy(dtype=np.float32),
    )

    fig = plt.figure(figsize=(20, 11), constrained_layout=True)
    ax1 = geo_ax(fig, 231)
    ax2 = geo_ax(fig, 232)
    ax3 = geo_ax(fig, 233)
    ax4 = fig.add_subplot(234)
    ax5 = fig.add_subplot(235)
    ax6 = fig.add_subplot(236)

    sampled = annual["sampled_day_count"].astype(np.float32)
    corr_valid = annual["corr_valid_day_count"].astype(np.float32)
    valid = annual["tic_swrf_bias_valid_day_count"].astype(np.float32)
    m1 = draw_map(ax1, lon, lat, sampled, "Annual sampled day count", cmap="YlGnBu", vmin=1, vmax=float(np.nanmax(sampled)))
    m2 = draw_map(ax2, lon, lat, corr_valid, "Annual corr-valid day count", cmap="PuBuGn", vmin=1, vmax=float(np.nanmax(corr_valid)))
    m3 = draw_map(ax3, lon, lat, valid, "Annual bias-valid day count", cmap="YlOrRd", vmin=1, vmax=float(np.nanmax(valid)))
    fig.colorbar(m1, ax=ax1, shrink=0.78, pad=0.02)
    fig.colorbar(m2, ax=ax2, shrink=0.78, pad=0.02)
    fig.colorbar(m3, ax=ax3, shrink=0.78, pad=0.02)

    ax4.plot(summary_df["date"], summary_df["grid_count_sampled"], color="#2563eb", linewidth=1.5, label="Sampled grids")
    ax4.plot(
        summary_df["date"],
        summary_df["grid_count_corr_valid"],
        color="#0f766e",
        linewidth=1.5,
        label="Corr-valid grids",
    )
    ax4.plot(
        summary_df["date"],
        summary_df["grid_count_tic_swrf_bias_valid"],
        color="#dc2626",
        linewidth=1.5,
        label="Bias-valid grids",
    )
    ax4.fill_between(
        summary_df["date"],
        summary_df["grid_count_tic_swrf_bias_valid"],
        color="#fecaca",
        alpha=0.28,
    )
    panel_title(ax4, "Daily sampled and valid grids")
    ax4.set_ylabel("Grid count")
    format_month_axis(ax4)
    ax4.legend(loc="upper right", frameon=False, fontsize=8)

    ax5.plot(summary_df["date"], corr_valid_ratio * 100.0, color="#0f766e", linewidth=1.5, label="Corr / sampled")
    ax5.plot(summary_df["date"], bias_valid_ratio * 100.0, color="#dc2626", linewidth=1.5, label="Bias / sampled")
    ax5.plot(summary_df["date"], bias_over_corr_ratio * 100.0, color="#7c3aed", linewidth=1.2, label="Bias / corr")
    ax5.fill_between(summary_df["date"], bias_over_corr_ratio * 100.0, color="#ddd6fe", alpha=0.28)
    panel_title(ax5, "Daily corr-valid vs bias-valid coverage")
    ax5.set_ylabel("Percent")
    ax5.set_ylim(0, 105)
    format_month_axis(ax5)
    ax5.legend(loc="upper right", frameon=False, fontsize=8)

    sampled_zonal = zonal_nanmean_by_lat(sampled)
    corr_zonal = zonal_nanmean_by_lat(corr_valid)
    bias_zonal = zonal_nanmean_by_lat(valid)
    ax6.plot(sampled_zonal, lat, color="#2563eb", linewidth=1.5, label="Sampled")
    ax6.plot(corr_zonal, lat, color="#0f766e", linewidth=1.5, label="Corr-valid")
    ax6.plot(bias_zonal, lat, color="#dc2626", linewidth=1.5, label="Bias-valid")
    panel_title(ax6, "Annual zonal mean day counts")
    ax6.set_xlabel("Day count")
    ax6.set_ylabel("Latitude")
    ax6.grid(alpha=0.25, linestyle="--")
    ax6.legend(loc="lower right", frameon=False, fontsize=8)

    return finish(fig, out_path, "2007 TIC Shortwave Bias Demo Sampling And Validity")


def plot_annual_bias_maps(
    fig_root: Path,
    overwrite: bool,
    lat: np.ndarray,
    lon: np.ndarray,
    annual: dict[str, np.ndarray],
) -> Path:
    out_path = fig_root / "tic_swrf_bias_demo_2007_figure2_annual_bias_maps.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    raw = annual["tic_swrf_bias_raw"]
    corr = annual["tic_swrf_bias_corr"]
    delta = annual["tic_swrf_bias_delta"]
    cf = annual["low_cloud_fraction_1l"]
    sw = annual["sw_incoming_toa"]

    irf_vmin, irf_vmax = shared_limits(raw, corr, 2.0, 98.0)

    fig = plt.figure(figsize=(18, 12), constrained_layout=True)
    axes = [geo_ax(fig, code) for code in [231, 232, 233, 234, 235, 236]]

    meshes = [
        draw_map(axes[0], lon, lat, raw, "Bias raw annual mean", cmap="cividis", vmin=irf_vmin, vmax=irf_vmax),
        draw_map(axes[1], lon, lat, corr, "Bias corrected annual mean", cmap="cividis", vmin=irf_vmin, vmax=irf_vmax),
        draw_map(axes[2], lon, lat, delta, "Bias corrected - raw", cmap="RdBu_r", norm=delta_norm(delta)),
        draw_map(axes[3], lon, lat, cf, "Low-cloud retrieval fraction annual mean", cmap="YlGnBu", vmin=0.0, vmax=1.0),
        draw_map(axes[4], lon, lat, sw, "Incoming shortwave annual mean", cmap="magma", vmin=float(np.nanpercentile(sw[np.isfinite(sw)], 2.0)), vmax=float(np.nanpercentile(sw[np.isfinite(sw)], 98.0))),
        draw_map(axes[5], lon, lat, annual["tic_swrf_bias_valid_day_count"], "Bias-valid day count", cmap="YlOrRd", vmin=1, vmax=float(np.nanmax(annual["tic_swrf_bias_valid_day_count"]))),
    ]

    for ax, mesh in zip(axes, meshes):
        fig.colorbar(mesh, ax=ax, shrink=0.78, pad=0.02)

    return finish(fig, out_path, "2007 TIC Shortwave Bias Demo Annual Maps")


def plot_context_delta_maps(
    fig_root: Path,
    overwrite: bool,
    lat: np.ndarray,
    lon: np.ndarray,
    annual: dict[str, np.ndarray],
) -> Path:
    out_path = fig_root / "tic_swrf_bias_demo_2007_figure3_context_delta_maps.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    albedo_delta = annual["albedo_corr"] - annual["albedo_raw"]
    lwp_delta = annual["lwp_corr"] - annual["lwp_raw"]
    nd_delta = annual["nd_corr_fad1p0"] - annual["nd_raw_fad1p0"]
    bias_delta = annual["tic_swrf_bias_delta"]

    fig = plt.figure(figsize=(16, 12), constrained_layout=True)
    axes = [geo_ax(fig, code) for code in [221, 222, 223, 224]]
    meshes = [
        draw_map(axes[0], lon, lat, albedo_delta, "Albedo corrected - raw", cmap="RdBu_r", norm=delta_norm(albedo_delta, 99.0)),
        draw_map(axes[1], lon, lat, lwp_delta, "LWP corrected - raw", cmap="RdBu_r", norm=delta_norm(lwp_delta)),
        draw_map(axes[2], lon, lat, nd_delta, "Nd corrected - raw", cmap="RdBu_r", norm=delta_norm(nd_delta)),
        draw_map(axes[3], lon, lat, bias_delta, "Bias corrected - raw", cmap="RdBu_r", norm=delta_norm(bias_delta)),
    ]
    for ax, mesh in zip(axes, meshes):
        fig.colorbar(mesh, ax=ax, shrink=0.78, pad=0.02)

    return finish(fig, out_path, "2007 Delta Context: Albedo, LWP, Nd, And TIC Bias")


def plot_daily_timeseries(fig_root: Path, overwrite: bool, summary_df: pd.DataFrame) -> Path:
    out_path = fig_root / "tic_swrf_bias_demo_2007_figure4_daily_timeseries.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    df = summary_df.copy()
    albedo_raw = summary_mean_column(df, "albedo_raw")
    albedo_corr = summary_mean_column(df, "albedo_corr")
    lwp_raw = summary_mean_column(df, "lwp_raw")
    lwp_corr = summary_mean_column(df, "lwp_corr")
    nd_raw = summary_mean_column(df, "nd_raw_fad1p0")
    nd_corr = summary_mean_column(df, "nd_corr_fad1p0")
    df["albedo_delta"] = albedo_corr - albedo_raw
    df["lwp_delta"] = lwp_corr - lwp_raw
    df["nd_delta"] = nd_corr - nd_raw

    fig, axes = plt.subplots(3, 2, figsize=(18, 14), constrained_layout=True)
    axes = axes.ravel()

    axes[0].plot(df["date"], df["tic_swrf_bias_raw_mean_global"], color="#2563eb", linewidth=1.3, label="Raw")
    axes[0].plot(df["date"], df["tic_swrf_bias_corr_mean_global"], color="#dc2626", linewidth=1.3, label="Corrected")
    panel_title(axes[0], "Daily mean TIC bias")
    axes[0].set_ylabel("W m-2")
    format_month_axis(axes[0])
    axes[0].legend(loc="upper right", frameon=False, fontsize=8)

    axes[1].plot(df["date"], df["tic_swrf_bias_delta_mean_global"], color="#7c3aed", linewidth=1.5)
    axes[1].fill_between(df["date"], df["tic_swrf_bias_delta_mean_global"], color="#ddd6fe", alpha=0.35)
    axes[1].axhline(0.0, color="#475569", linewidth=0.8, linestyle="--")
    panel_title(axes[1], "Daily mean TIC bias delta")
    axes[1].set_ylabel("W m-2")
    format_month_axis(axes[1])

    axes[2].plot(df["date"], albedo_raw, color="#2563eb", linewidth=1.3, label="Raw")
    axes[2].plot(df["date"], albedo_corr, color="#dc2626", linewidth=1.3, label="Corrected")
    panel_title(axes[2], "Daily mean albedo")
    axes[2].set_ylabel("1")
    format_month_axis(axes[2])
    axes[2].legend(loc="upper right", frameon=False, fontsize=8)

    axes[3].plot(df["date"], lwp_raw, color="#2563eb", linewidth=1.3, label="Raw")
    axes[3].plot(df["date"], lwp_corr, color="#dc2626", linewidth=1.3, label="Corrected")
    panel_title(axes[3], "Daily mean LWP")
    axes[3].set_ylabel("g m-2")
    format_month_axis(axes[3])
    axes[3].legend(loc="upper right", frameon=False, fontsize=8)

    axes[4].plot(df["date"], nd_raw, color="#2563eb", linewidth=1.3, label="Raw")
    axes[4].plot(df["date"], nd_corr, color="#dc2626", linewidth=1.3, label="Corrected")
    panel_title(axes[4], "Daily mean Nd")
    axes[4].set_ylabel("cm-3")
    format_month_axis(axes[4])
    axes[4].legend(loc="upper right", frameon=False, fontsize=8)

    ax = axes[5]
    ax.plot(df["date"], df["low_cloud_fraction_1l_mean_global"], color="#0f766e", linewidth=1.4, label="Low-cloud retrieval fraction")
    ax.set_ylabel("Low-cloud fraction")
    panel_title(ax, "Daily low-cloud fraction and incoming shortwave")
    format_month_axis(ax)
    ax2 = ax.twinx()
    ax2.plot(df["date"], df["sw_incoming_toa_mean_global"], color="#ea580c", linewidth=1.3, label="SW incoming")
    ax2.set_ylabel("W m-2")
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="upper right", frameon=False, fontsize=8)

    return finish(fig, out_path, "2007 TIC Shortwave Bias Demo Daily Time Series")


def plot_relationships(fig_root: Path, overwrite: bool, summary_df: pd.DataFrame) -> Path:
    out_path = fig_root / "tic_swrf_bias_demo_2007_figure5_relationships.png"
    if maybe_skip(out_path, overwrite):
        return out_path

    df = summary_df.copy()
    df["albedo_delta"] = summary_mean_column(df, "albedo_corr") - summary_mean_column(df, "albedo_raw")
    df["lwp_delta"] = summary_mean_column(df, "lwp_corr") - summary_mean_column(df, "lwp_raw")
    df["nd_delta"] = summary_mean_column(df, "nd_corr_fad1p0") - summary_mean_column(df, "nd_raw_fad1p0")

    fig, axes = plt.subplots(2, 2, figsize=(14, 11), constrained_layout=True)
    axes = axes.ravel()

    scatter_with_fit(
        axes[0],
        df["albedo_delta"].to_numpy(dtype=np.float32),
        df["tic_swrf_bias_delta_mean_global"].to_numpy(dtype=np.float32),
        "Daily delta albedo vs delta bias",
        "Delta albedo",
        "Delta bias (W m-2)",
        "#0f766e",
    )
    scatter_with_fit(
        axes[1],
        df["lwp_delta"].to_numpy(dtype=np.float32),
        df["tic_swrf_bias_delta_mean_global"].to_numpy(dtype=np.float32),
        "Daily delta LWP vs delta bias",
        "Delta LWP (g m-2)",
        "Delta bias (W m-2)",
        "#2563eb",
    )
    scatter_with_fit(
        axes[2],
        df["nd_delta"].to_numpy(dtype=np.float32),
        df["tic_swrf_bias_delta_mean_global"].to_numpy(dtype=np.float32),
        "Daily delta Nd vs delta bias",
        "Delta Nd (cm-3)",
        "Delta bias (W m-2)",
        "#7c3aed",
    )

    axes[3].hist(df["tic_swrf_bias_delta_mean_global"].dropna().to_numpy(dtype=np.float32), bins=24, color="#f97316", alpha=0.85, edgecolor="white")
    panel_title(axes[3], "Distribution of daily delta bias")
    axes[3].set_xlabel("Delta bias (W m-2)")
    axes[3].set_ylabel("Day count")
    axes[3].grid(axis="y", alpha=0.25, linestyle="--")

    return finish(fig, out_path, "2007 TIC Shortwave Bias Demo Daily Relationships")


def main() -> int:
    args = parse_args()
    args.fig_root.mkdir(parents=True, exist_ok=True)

    summary_df = pd.read_csv(args.summary_csv)
    summary_df["date"] = pd.to_datetime(summary_df["date"], format="%Y%m%d")
    summary_df = summary_df.sort_values("date").reset_index(drop=True)

    lat, lon, annual = load_annual_fields(args.annual_nc)

    outputs = [
        plot_sampling_overview(args.fig_root, args.overwrite, lat, lon, annual, summary_df),
        plot_annual_bias_maps(args.fig_root, args.overwrite, lat, lon, annual),
        plot_context_delta_maps(args.fig_root, args.overwrite, lat, lon, annual),
        plot_daily_timeseries(args.fig_root, args.overwrite, summary_df),
        plot_relationships(args.fig_root, args.overwrite, summary_df),
    ]

    print("[DONE] Generated figures:")
    for path in outputs:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
