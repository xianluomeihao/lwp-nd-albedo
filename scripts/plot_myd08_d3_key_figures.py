#!/usr/bin/env python
"""
Generate key figures for the MYD08_D3 L3 report.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from netCDF4 import Dataset

try:
    import cartopy.crs as ccrs
except ImportError:  # pragma: no cover - plotting fallback for minimal envs
    ccrs = None


MAP_COLOR_LIMITS = {
    "daily": {
        "lwp": (0, 400),
        "nd": (0, 250),
        "albedo": (0, 1),
        "qc": (0, 1),
    },
    "monthly": {
        "lwp": (0, 250),
        "nd": (0, 200),
        "albedo": (0, 1),
        "qc": (0, 1),
    },
    "annual": {
        "lwp": (0, 200),
        "nd": (0, 200),
        "albedo": (0, 1),
        "qc": (0, 1),
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plot key figures for the MYD08_D3 project report.")
    parser.add_argument(
        "--input-root",
        type=Path,
        default=Path(r"H:\MYD"),
        help="Root directory containing original yearly HDF inputs.",
    )
    parser.add_argument(
        "--daily-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_derived"),
        help="Root directory containing daily derived NetCDF files.",
    )
    parser.add_argument(
        "--agg-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_aggregated"),
        help="Root directory containing aggregated outputs.",
    )
    parser.add_argument(
        "--fig-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\figures"),
        help="Directory where PNG figures will be written.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing PNGs.",
    )
    return parser.parse_args()


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def maybe_skip(path: Path, overwrite: bool) -> bool:
    return path.exists() and not overwrite


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read_grid(path: Path, variable: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    with Dataset(path) as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
        lon = np.asarray(ds.variables["lon"][:], dtype=np.float32)
        arr = np.asarray(ds.variables[variable][0], dtype=np.float32)
    return lat, lon, arr


def make_map_axes(rows: int, cols: int, figsize: tuple[float, float]) -> tuple[plt.Figure, np.ndarray]:
    subplot_kw = {"projection": ccrs.PlateCarree()} if ccrs is not None else {}
    return plt.subplots(rows, cols, figsize=figsize, constrained_layout=True, subplot_kw=subplot_kw)


def setup_map_axis(ax: plt.Axes, title: str) -> None:
    ax.set_title(title, fontsize=11)
    if ccrs is not None:
        ax.set_extent([-180, 180, -90, 90], crs=ccrs.PlateCarree())
        ax.coastlines(resolution="110m", linewidth=0.45, color="#1f1f1f")
        ax.gridlines(draw_labels=False, linewidth=0.3, alpha=0.35, linestyle="--")
        return

    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.grid(True, lw=0.3, alpha=0.4)


def plot_map(
    ax: plt.Axes,
    lat: np.ndarray,
    lon: np.ndarray,
    data: np.ndarray,
    title: str,
    cmap: str,
    vmin: float | None = None,
    vmax: float | None = None,
) -> None:
    kwargs = {
        "shading": "auto",
        "cmap": cmap,
        "vmin": vmin,
        "vmax": vmax,
    }
    if ccrs is not None:
        kwargs["transform"] = ccrs.PlateCarree()

    mesh = ax.pcolormesh(lon, lat, data, **kwargs)
    setup_map_axis(ax, title)
    ax.figure.colorbar(mesh, ax=ax, shrink=0.85, pad=0.03)


def plot_completeness(input_root: Path, daily_root: Path, fig_path: Path, overwrite: bool) -> Path:
    if maybe_skip(fig_path, overwrite):
        return fig_path
    ensure_parent(fig_path)

    years = list(range(2007, 2018))
    input_counts = [len(list((input_root / str(year)).glob("MYD08_D3.A*.hdf"))) for year in years]
    output_counts = [len(list((daily_root / str(year)).glob("*_derived.nc"))) for year in years]

    fig, ax = plt.subplots(figsize=(11, 5))
    x = np.arange(len(years))
    width = 0.36
    ax.bar(x - width / 2, input_counts, width=width, label="Input HDF count", color="#4C78A8")
    ax.bar(x + width / 2, output_counts, width=width, label="Derived daily NetCDF count", color="#F58518")
    ax.set_xticks(x)
    ax.set_xticklabels(years)
    ax.set_ylabel("File count")
    ax.set_title("Data Completeness: 2007-2017 Input vs Output Counts")
    ax.legend()
    ax.grid(True, axis="y", lw=0.4, alpha=0.4)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return fig_path


def plot_daily_maps(daily_root: Path, fig_path: Path, overwrite: bool) -> Path:
    if maybe_skip(fig_path, overwrite):
        return fig_path
    ensure_parent(fig_path)

    sample = daily_root / "2007" / "MYD08_D3.A2007001.061.2018037033939_derived.nc"
    with Dataset(sample) as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
        lon = np.asarray(ds.variables["lon"][:], dtype=np.float32)
        lwp = np.asarray(ds.variables["lwp_liquid"][0], dtype=np.float32)
        nd = np.asarray(ds.variables["nd_liquid_fad1p0"][0], dtype=np.float32)
        albedo = np.asarray(ds.variables["albedo_liquid"][0], dtype=np.float32)
        qc = np.asarray(ds.variables["qc_valid_liquid"][0], dtype=np.float32)

    limits = MAP_COLOR_LIMITS["daily"]
    fig, axes = make_map_axes(2, 2, figsize=(14, 8))
    plot_map(axes[0, 0], lat, lon, lwp, "Daily LWP (2007-01-01)", "Blues", *limits["lwp"])
    plot_map(axes[0, 1], lat, lon, nd, "Daily Nd (f_ad=1.0, 2007-01-01)", "viridis", *limits["nd"])
    plot_map(axes[1, 0], lat, lon, albedo, "Daily Albedo (2007-01-01)", "cividis", *limits["albedo"])
    plot_map(axes[1, 1], lat, lon, qc, "Daily QC Valid Mask (2007-01-01)", "gray", *limits["qc"])
    fig.suptitle("Example Daily Derived Fields from MYD08_D3", fontsize=14)
    fig.savefig(fig_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return fig_path


def plot_monthly_maps(agg_root: Path, fig_path: Path, overwrite: bool) -> Path:
    if maybe_skip(fig_path, overwrite):
        return fig_path
    ensure_parent(fig_path)

    sample = agg_root / "monthly" / "2007" / "MYD08_D3_derived_200701_monthly.nc"
    with Dataset(sample) as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
        lon = np.asarray(ds.variables["lon"][:], dtype=np.float32)
        lwp = np.asarray(ds.variables["lwp_liquid"][0], dtype=np.float32)
        nd = np.asarray(ds.variables["nd_liquid_fad1p0"][0], dtype=np.float32)
        albedo = np.asarray(ds.variables["albedo_liquid"][0], dtype=np.float32)
        qc = np.asarray(ds.variables["qc_valid_liquid_fraction"][0], dtype=np.float32)

    limits = MAP_COLOR_LIMITS["monthly"]
    fig, axes = make_map_axes(2, 2, figsize=(14, 8))
    plot_map(axes[0, 0], lat, lon, lwp, "Monthly Mean LWP (2007-01)", "Blues", *limits["lwp"])
    plot_map(axes[0, 1], lat, lon, nd, "Monthly Mean Nd (f_ad=1.0, 2007-01)", "viridis", *limits["nd"])
    plot_map(axes[1, 0], lat, lon, albedo, "Monthly Mean Albedo (2007-01)", "cividis", *limits["albedo"])
    plot_map(axes[1, 1], lat, lon, qc, "Monthly QC Valid Fraction (2007-01)", "magma", *limits["qc"])
    fig.suptitle("Example Monthly Mean Fields from Derived Daily Products", fontsize=14)
    fig.savefig(fig_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return fig_path


def plot_annual_maps(agg_root: Path, fig_path: Path, overwrite: bool) -> Path:
    if maybe_skip(fig_path, overwrite):
        return fig_path
    ensure_parent(fig_path)

    sample = agg_root / "annual" / "2007" / "MYD08_D3_derived_2007_annual.nc"
    with Dataset(sample) as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
        lon = np.asarray(ds.variables["lon"][:], dtype=np.float32)
        lwp = np.asarray(ds.variables["lwp_liquid"][0], dtype=np.float32)
        nd = np.asarray(ds.variables["nd_liquid_fad1p0"][0], dtype=np.float32)
        albedo = np.asarray(ds.variables["albedo_liquid"][0], dtype=np.float32)
        qc = np.asarray(ds.variables["qc_valid_liquid_fraction"][0], dtype=np.float32)

    limits = MAP_COLOR_LIMITS["annual"]
    fig, axes = make_map_axes(2, 2, figsize=(14, 8))
    plot_map(axes[0, 0], lat, lon, lwp, "Annual Mean LWP (2007)", "Blues", *limits["lwp"])
    plot_map(axes[0, 1], lat, lon, nd, "Annual Mean Nd (f_ad=1.0, 2007)", "viridis", *limits["nd"])
    plot_map(axes[1, 0], lat, lon, albedo, "Annual Mean Albedo (2007)", "cividis", *limits["albedo"])
    plot_map(axes[1, 1], lat, lon, qc, "Annual QC Valid Fraction (2007)", "magma", *limits["qc"])
    fig.suptitle("Example Annual Mean Fields from Derived Daily Products", fontsize=14)
    fig.savefig(fig_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return fig_path


def plot_annual_global_timeseries(agg_root: Path, fig_path: Path, overwrite: bool) -> Path:
    if maybe_skip(fig_path, overwrite):
        return fig_path
    ensure_parent(fig_path)

    rows = read_csv_rows(agg_root / "annual_global_means_2007_2017.csv")
    years = np.array([int(r["year"]) for r in rows])
    lwp = np.array([float(r["lwp_liquid_global_mean"]) for r in rows])
    nd = np.array([float(r["nd_liquid_fad1p0_global_mean"]) for r in rows])
    albedo = np.array([float(r["albedo_liquid_global_mean"]) for r in rows])
    qc = np.array([float(r["qc_valid_liquid_fraction_global_mean"]) for r in rows])

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    series = [
        (lwp, "Annual Global Mean LWP", "g m-2", "#1f77b4"),
        (nd, "Annual Global Mean Nd (f_ad=1.0)", "cm-3", "#2ca02c"),
        (albedo, "Annual Global Mean Albedo", "1", "#7f7f7f"),
        (qc, "Annual Global Mean QC Valid Fraction", "1", "#d62728"),
    ]
    for ax, (vals, title, ylabel, color) in zip(axes.ravel(), series):
        ax.plot(years, vals, marker="o", color=color, lw=2)
        coeff = np.polyfit(years, vals, 1)
        ax.plot(years, np.polyval(coeff, years), "--", color="black", lw=1)
        ax.set_title(title)
        ax.set_xlabel("Year")
        ax.set_ylabel(ylabel)
        ax.grid(True, lw=0.4, alpha=0.4)
    fig.suptitle("Annual Area-Weighted Global Means (2007-2017)", fontsize=14)
    fig.savefig(fig_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return fig_path


def plot_liquid_vs_1l(agg_root: Path, fig_path: Path, overwrite: bool) -> Path:
    if maybe_skip(fig_path, overwrite):
        return fig_path
    ensure_parent(fig_path)

    rows = read_csv_rows(agg_root / "annual_global_means_2007_2017.csv")
    years = np.array([int(r["year"]) for r in rows])
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    specs = [
        ("lwp_liquid_global_mean", "lwp_1l_global_mean", "LWP", "g m-2"),
        ("nd_liquid_fad1p0_global_mean", "nd_1l_fad1p0_global_mean", "Nd (f_ad=1.0)", "cm-3"),
        ("albedo_liquid_global_mean", "albedo_1l_global_mean", "Albedo", "1"),
        ("qc_valid_liquid_fraction_global_mean", "qc_valid_1l_fraction_global_mean", "QC Valid Fraction", "1"),
    ]
    for ax, (liquid_col, one_col, title, ylabel) in zip(axes.ravel(), specs):
        liquid = np.array([float(r[liquid_col]) for r in rows])
        one = np.array([float(r[one_col]) for r in rows])
        ax.plot(years, liquid, marker="o", lw=2, label="Liquid", color="#1f77b4")
        ax.plot(years, one, marker="s", lw=2, label="1L", color="#ff7f0e")
        ax.set_title(f"Liquid vs 1L: {title}")
        ax.set_xlabel("Year")
        ax.set_ylabel(ylabel)
        ax.grid(True, lw=0.4, alpha=0.4)
        ax.legend()
    fig.suptitle("Comparison Between Standard Liquid and 1L Products", fontsize=14)
    fig.savefig(fig_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return fig_path


def plot_fad_sensitivity(agg_root: Path, fig_path: Path, overwrite: bool) -> Path:
    if maybe_skip(fig_path, overwrite):
        return fig_path
    ensure_parent(fig_path)

    rows = read_csv_rows(agg_root / "annual_global_means_2007_2017.csv")
    years = np.array([int(r["year"]) for r in rows])
    nd10 = np.array([float(r["nd_liquid_fad1p0_global_mean"]) for r in rows])
    nd08 = np.array([float(r["nd_liquid_fad0p8_global_mean"]) for r in rows])
    ratio = nd08 / nd10

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), constrained_layout=True)
    axes[0].plot(years, nd10, marker="o", lw=2, label="f_ad=1.0", color="#2ca02c")
    axes[0].plot(years, nd08, marker="s", lw=2, label="f_ad=0.8", color="#9467bd")
    axes[0].set_title("Nd Sensitivity to f_ad")
    axes[0].set_xlabel("Year")
    axes[0].set_ylabel("cm-3")
    axes[0].grid(True, lw=0.4, alpha=0.4)
    axes[0].legend()

    axes[1].plot(years, ratio, marker="o", lw=2, color="#8c564b")
    axes[1].axhline(np.sqrt(0.8), color="black", ls="--", lw=1, label="sqrt(0.8)")
    axes[1].set_title("Ratio Nd(f_ad=0.8) / Nd(f_ad=1.0)")
    axes[1].set_xlabel("Year")
    axes[1].set_ylabel("Ratio")
    axes[1].grid(True, lw=0.4, alpha=0.4)
    axes[1].legend()

    fig.suptitle("Sub-Adiabatic Sensitivity Check", fontsize=14)
    fig.savefig(fig_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return fig_path


def main() -> int:
    args = parse_args()
    args.fig_root.mkdir(parents=True, exist_ok=True)

    outputs = []
    outputs.append(plot_completeness(args.input_root, args.daily_root, args.fig_root / "fig01_data_completeness.png", args.overwrite))
    outputs.append(plot_daily_maps(args.daily_root, args.fig_root / "fig02_daily_example_maps_20070101.png", args.overwrite))
    outputs.append(plot_monthly_maps(args.agg_root, args.fig_root / "fig03_monthly_example_maps_200701.png", args.overwrite))
    outputs.append(plot_annual_maps(args.agg_root, args.fig_root / "fig04_annual_example_maps_2007.png", args.overwrite))
    outputs.append(plot_annual_global_timeseries(args.agg_root, args.fig_root / "fig05_annual_global_timeseries.png", args.overwrite))
    outputs.append(plot_liquid_vs_1l(args.agg_root, args.fig_root / "fig06_liquid_vs_1l_comparison.png", args.overwrite))
    outputs.append(plot_fad_sensitivity(args.agg_root, args.fig_root / "fig07_fad_sensitivity.png", args.overwrite))

    for path in outputs:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
