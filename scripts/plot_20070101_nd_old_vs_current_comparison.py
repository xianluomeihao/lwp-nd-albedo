#!/usr/bin/env python
"""
Build a teacher-facing comparison figure for the 2007-01-01 Nd discrepancy.

The "old version" is represented as the broader Stage D TIC-LC case coverage,
because no archived old Nd daily field is available in the workspace. The
current version is the Ma-LUT daily 1-degree Nd product.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import netCDF4 as nc
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap

try:
    import cartopy.crs as ccrs
except ImportError:
    ccrs = None


GRID_SHAPE = (180, 360)
LAT_VALUES = np.arange(89.5, -90.0, -1.0, dtype=np.float32)
LON_VALUES = np.arange(-179.5, 180.0, 1.0, dtype=np.float32)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Plot 20070101 old-vs-current Nd comparison figure and counts table."
    )
    parser.add_argument(
        "--cases-csv",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\tic_lc_cases\2007\TIC_LC_cases_20070101.csv"),
        help="Stage D TIC-LC case CSV for 20070101.",
    )
    parser.add_argument(
        "--delivery-csv",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_delivery\2007\ma_delivery_20070101.csv"),
        help="Stage E delivery CSV for 20070101.",
    )
    parser.add_argument(
        "--daily-nc",
        type=Path,
        default=Path(r"G:\lwp-nd-albedo\2007\20070101_daily_1deg.nc"),
        help="Current daily 1-degree Nd NetCDF for 20070101.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\ma_lut_diagnostics\20070101"),
        help="Directory for the output PNG, CSV, and Markdown explanation.",
    )
    return parser.parse_args()


def counts_from_grid(df: pd.DataFrame) -> np.ndarray:
    data = np.full(GRID_SHAPE, np.nan, dtype=np.float32)
    grouped = df.groupby(["grid_row", "grid_col"]).size()
    for (row, col), count in grouped.items():
        data[int(row), int(col)] = float(count)
    return data


def presence_from_mask(mask: np.ndarray) -> np.ndarray:
    out = np.full(mask.shape, np.nan, dtype=np.float32)
    out[mask] = 1.0
    return out.astype(np.float32)


def grid_set_from_mask(mask: np.ndarray) -> set[tuple[int, int]]:
    rows, cols = np.where(mask)
    return {(int(r), int(c)) for r, c in zip(rows, cols)}


def grid_set_from_df(df: pd.DataFrame) -> set[tuple[int, int]]:
    return set(map(tuple, df[["grid_row", "grid_col"]].drop_duplicates().to_numpy()))


def add_map_axis(fig: plt.Figure, code: int):
    if ccrs is not None:
        ax = fig.add_subplot(code, projection=ccrs.PlateCarree())
        ax.set_extent([-180, 180, -90, 90], crs=ccrs.PlateCarree())
        ax.coastlines(linewidth=0.45, color="#374151")
    else:
        ax = fig.add_subplot(code)
        ax.set_xlim(-180, 180)
        ax.set_ylim(-90, 90)
    ax.set_facecolor("#f3f4f6")
    ax.set_xticks(np.arange(-180, 181, 60))
    ax.set_yticks(np.arange(-90, 91, 30))
    ax.tick_params(labelsize=8)
    return ax


def plot_map(ax, data: np.ndarray, title: str, cmap: str | ListedColormap, vmin=None, vmax=None, cbar_label: str = ""):
    mesh_kwargs = {
        "cmap": cmap,
        "vmin": vmin,
        "vmax": vmax,
        "shading": "auto",
    }
    if ccrs is not None:
        mesh = ax.pcolormesh(LON_VALUES, LAT_VALUES, data, transform=ccrs.PlateCarree(), **mesh_kwargs)
    else:
        mesh = ax.pcolormesh(LON_VALUES, LAT_VALUES, data, **mesh_kwargs)
    ax.set_title(title, fontsize=10)
    cbar = plt.colorbar(mesh, ax=ax, orientation="horizontal", pad=0.04, fraction=0.05)
    cbar.ax.tick_params(labelsize=8)
    cbar.set_label(cbar_label, fontsize=8)


def build_markdown(
    output_path: Path,
    figure_path: Path,
    counts_csv_path: Path,
    rows: list[dict[str, object]],
    stage_d_grids: int,
    delivery_grids: int,
    raw_grids: int,
    corr_grids: int,
    raw_outside: int,
    corr_outside: int,
) -> None:
    table_lines = [
        "| Item | Rows | Unique 1deg grids | Notes |",
        "|---|---:|---:|---|",
    ]
    for row in rows:
        table_lines.append(
            f"| {row['item']} | {row['rows']} | {row['unique_grids']} | {row['notes']} |"
        )

    output_path.write_text(
        "\n".join(
            [
                "# 20070101 Nd old-vs-current comparison",
                "",
                f"Figure: ![{figure_path.name}]({figure_path.as_posix()})",
                "",
                f"Counts CSV: `{counts_csv_path}`",
                "",
                "## Key points",
                "",
                f"- `Stage D TIC_LC_cases` covers `{stage_d_grids}` 1deg grids on 20070101.",
                f"- Strict `ma_delivery` covers `{delivery_grids}` 1deg grids on 20070101.",
                f"- Current daily `Nd raw` covers `{raw_grids}` 1deg grids; current daily `Nd corr` covers `{corr_grids}` 1deg grids.",
                f"- Current daily `Nd raw` has `{raw_outside}` grids outside the current Stage D grid set; current daily `Nd corr` has `{corr_outside}`.",
                "- So the current product is not a simple redraw of the current Stage D case mask. It is a profile-aggregated product built directly from Ma orbit CSV files.",
                "",
                "## Sample counts",
                "",
                *table_lines,
                "",
                "## Reading guide",
                "",
                "- Upper-left shows the broad old-style proxy coverage: current `Stage D TIC_LC_cases` row counts per grid.",
                "- Upper-right shows the strict Stage E delivery coverage after QC.",
                "- Lower-left and lower-middle show where the current daily NetCDF actually has raw/corrected Nd values.",
                "- Lower-right and lower-middle value maps show the current Nd magnitudes only where the daily file is finite.",
            ]
        ),
        encoding="utf-8",
    )


def main() -> int:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    cases = pd.read_csv(args.cases_csv)
    delivery = pd.read_csv(args.delivery_csv)
    ds = nc.Dataset(args.daily_nc)

    stage_d_counts = counts_from_grid(cases)
    delivery_counts = counts_from_grid(delivery)

    nd_raw = np.asarray(ds.variables["nd_raw_fad1p0"][0], dtype=np.float32)
    nd_corr = np.asarray(ds.variables["nd_corr_fad1p0"][0], dtype=np.float32)
    raw_mask = np.isfinite(nd_raw)
    corr_mask = np.isfinite(nd_corr)

    raw_presence = presence_from_mask(raw_mask)
    corr_presence = presence_from_mask(corr_mask)

    stage_d_grids = grid_set_from_df(cases)
    delivery_grids = grid_set_from_df(delivery)
    raw_grids = grid_set_from_mask(raw_mask)
    corr_grids = grid_set_from_mask(corr_mask)

    rows = [
        {
            "item": "Stage D TIC_LC_cases",
            "rows": len(cases),
            "unique_grids": len(stage_d_grids),
            "notes": "Current broad case-mask proxy for the old-style sampled domain",
        },
        {
            "item": "Stage E ma_delivery",
            "rows": len(delivery),
            "unique_grids": len(delivery_grids),
            "notes": "Strict QC delivery rows used for handoff, not the final daily Nd skeleton",
        },
        {
            "item": "Current daily Nd raw",
            "rows": int(raw_mask.sum()),
            "unique_grids": len(raw_grids),
            "notes": "Finite nd_raw_fad1p0 cells in the current daily NetCDF",
        },
        {
            "item": "Current daily Nd corr",
            "rows": int(corr_mask.sum()),
            "unique_grids": len(corr_grids),
            "notes": "Finite nd_corr_fad1p0 cells in the current daily NetCDF",
        },
        {
            "item": "Current raw outside Stage D",
            "rows": "",
            "unique_grids": len(raw_grids - stage_d_grids),
            "notes": "Grids present in current raw Nd but absent from the current Stage D case grid set",
        },
        {
            "item": "Current corr outside Stage D",
            "rows": "",
            "unique_grids": len(corr_grids - stage_d_grids),
            "notes": "Grids present in current corrected Nd but absent from the current Stage D case grid set",
        },
    ]

    counts_csv = args.output_dir / "20070101_nd_old_vs_current_sample_counts.csv"
    with counts_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["item", "rows", "unique_grids", "notes"])
        writer.writeheader()
        writer.writerows(rows)

    nd_vmax = float(np.nanpercentile(np.concatenate([nd_raw[raw_mask], nd_corr[corr_mask]]), 98))
    count_vmax = float(np.nanpercentile(stage_d_counts[np.isfinite(stage_d_counts)], 98))
    delivery_vmax = float(np.nanmax(delivery_counts[np.isfinite(delivery_counts)]))

    fig = plt.figure(figsize=(17, 9))
    fig.suptitle("20070101 old-vs-current Nd comparison", fontsize=16, y=0.98)

    ax1 = add_map_axis(fig, 231)
    plot_map(
        ax1,
        stage_d_counts,
        f"Old-version proxy: Stage D TIC_LC_cases coverage\n{len(stage_d_grids)} grids",
        cmap="viridis",
        vmin=1,
        vmax=max(2.0, count_vmax),
        cbar_label="Stage D rows per 1deg grid",
    )

    ax2 = add_map_axis(fig, 232)
    plot_map(
        ax2,
        delivery_counts,
        f"Strict Stage E ma_delivery coverage\n{len(delivery_grids)} grids",
        cmap="plasma",
        vmin=1,
        vmax=max(2.0, delivery_vmax),
        cbar_label="Delivery rows per 1deg grid",
    )

    coverage_cmap = ListedColormap(["#d97706"])

    ax3 = add_map_axis(fig, 233)
    plot_map(
        ax3,
        raw_presence,
        f"Current daily Nd raw coverage\n{len(raw_grids)} grids",
        cmap=coverage_cmap,
        vmin=0,
        vmax=1,
        cbar_label="1 = finite nd_raw_fad1p0",
    )

    ax4 = add_map_axis(fig, 234)
    plot_map(
        ax4,
        corr_presence,
        f"Current daily Nd corr coverage\n{len(corr_grids)} grids",
        cmap=coverage_cmap,
        vmin=0,
        vmax=1,
        cbar_label="1 = finite nd_corr_fad1p0",
    )

    ax5 = add_map_axis(fig, 235)
    plot_map(
        ax5,
        nd_raw,
        "Current daily Nd raw values",
        cmap="magma",
        vmin=0,
        vmax=nd_vmax,
        cbar_label="Nd raw (cm^-3)",
    )

    ax6 = add_map_axis(fig, 236)
    plot_map(
        ax6,
        nd_corr,
        "Current daily Nd corr values",
        cmap="magma",
        vmin=0,
        vmax=nd_vmax,
        cbar_label="Nd corr (cm^-3)",
    )

    fig.tight_layout(rect=(0, 0, 1, 0.965))
    figure_path = args.output_dir / "20070101_nd_old_vs_current_comparison.png"
    fig.savefig(figure_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    ds.close()

    md_path = args.output_dir / "20070101_nd_old_vs_current_explanation.md"
    build_markdown(
        output_path=md_path,
        figure_path=figure_path,
        counts_csv_path=counts_csv,
        rows=rows,
        stage_d_grids=len(stage_d_grids),
        delivery_grids=len(delivery_grids),
        raw_grids=len(raw_grids),
        corr_grids=len(corr_grids),
        raw_outside=len(raw_grids - stage_d_grids),
        corr_outside=len(corr_grids - stage_d_grids),
    )

    print(f"[OK] Wrote figure: {figure_path}")
    print(f"[OK] Wrote counts: {counts_csv}")
    print(f"[OK] Wrote explanation: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
