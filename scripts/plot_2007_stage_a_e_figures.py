from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap, LogNorm
from netCDF4 import Dataset

try:
    import cartopy.crs as ccrs
except ImportError:
    ccrs = None

from active_product_utils import find_derived_netcdf


ROOT = Path(r"D:\pyproject\lwp-nd-albedo")
OUT_ROOT = ROOT / "output"
YEAR = 2007
SAMPLE_DAY = date(2007, 1, 1)

STAGE_TITLES = {
    "A": "Stage A: active product catalog",
    "B": "Stage B: CALIPSO sampling mask",
    "C": "Stage C: MODIS subset on sampled grids",
    "D": "Stage D: TIC-LC scene screening",
    "E": "Stage E: final delivery diagnostics",
}


def extract_day(value: str) -> pd.Timestamp:
    match = re.search(r"(20\d{6})", value)
    if not match:
        raise ValueError(f"Cannot find YYYYMMDD in {value}")
    return pd.Timestamp(match.group(1))


def nc2d(path: Path, var_name: str) -> np.ndarray:
    with Dataset(path) as ds:
        var = ds.variables[var_name]
        data = var[0] if getattr(var, "ndim", 0) == 3 else var[:]
        if np.ma.isMaskedArray(data):
            data = data.filled(np.nan)
        arr = np.asarray(data)
        fill_value = getattr(var, "_FillValue", None)
        if fill_value is not None and np.issubdtype(arr.dtype, np.floating):
            arr = arr.astype(np.float32, copy=False)
            arr[arr == fill_value] = np.nan
        return arr


def nc_coords(path: Path) -> tuple[np.ndarray, np.ndarray]:
    with Dataset(path) as ds:
        lat = np.asarray(ds.variables["lat"][:], dtype=np.float32)
        lon = np.asarray(ds.variables["lon"][:], dtype=np.float32)
    return lat, lon


def geo_ax(fig: plt.Figure, code: int):
    if ccrs is not None:
        ax = fig.add_subplot(code, projection=ccrs.PlateCarree())
        ax.set_global()
        ax.coastlines(linewidth=0.5, color="#4b5563")
        return ax
    ax = fig.add_subplot(code)
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(alpha=0.25, linestyle="--")
    return ax


def draw_map(
    ax,
    lon: np.ndarray,
    lat: np.ndarray,
    data: np.ndarray,
    title: str,
    cmap: str | ListedColormap = "viridis",
    vmin: float | None = None,
    vmax: float | None = None,
    norm=None,
):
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


def panel_title(ax, title: str):
    ax.set_title(title, fontsize=12, pad=3)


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


def format_month_axis(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.grid(alpha=0.25, linestyle="--")


def stage_a_paths() -> tuple[Path, Path]:
    out_dir = OUT_ROOT / "stage_a_e_figures" / str(YEAR)
    return OUT_ROOT / "catalog" / "active_product_index_20070101_20071231.csv", out_dir / "stageA_catalog_overview_2007.png"


def plot_stage_a(overwrite: bool) -> Path:
    catalog_path, out_path = stage_a_paths()
    if out_path.exists() and not overwrite:
        return out_path

    df = pd.read_csv(catalog_path, usecols=["date", "pair_status"])
    df["date"] = pd.to_datetime(df["date"])
    days = pd.date_range(f"{YEAR}-01-01", f"{YEAR}-12-31", freq="D")

    daily_count = df.groupby("date").size().reindex(days, fill_value=0)
    status_daily = (
        pd.crosstab(df["date"], df["pair_status"])
        .reindex(days, fill_value=0)
        .sort_index(axis=1)
    )
    annual_status = df["pair_status"].value_counts().sort_values(ascending=False)
    monthly_all_present = (
        df.assign(month=df["date"].dt.to_period("M"), ok=df["pair_status"].eq("all_present"))
        .groupby("month")["ok"]
        .mean()
    )

    fig, axes = plt.subplots(2, 2, figsize=(16, 10), constrained_layout=True)
    axes = axes.ravel()
    axes[0].plot(days, daily_count.values, color="#1d4ed8", linewidth=1.7)
    axes[0].fill_between(days, daily_count.values, color="#93c5fd", alpha=0.35)
    panel_title(axes[0], "Daily orbit-pair records")
    axes[0].set_ylabel("Records")
    format_month_axis(axes[0])

    colors = ["#2563eb", "#f59e0b", "#ef4444", "#14b8a6", "#8b5cf6", "#64748b"]
    axes[1].stackplot(
        days,
        *[status_daily[col].values for col in status_daily.columns],
        labels=list(status_daily.columns),
        colors=colors[: len(status_daily.columns)],
        alpha=0.9,
    )
    panel_title(axes[1], "Daily pair-status composition")
    axes[1].set_ylabel("Records")
    format_month_axis(axes[1])
    axes[1].legend(loc="upper right", fontsize=8, frameon=False)

    axes[2].bar(
        annual_status.index.astype(str),
        annual_status.values,
        color=colors[: len(annual_status)],
        edgecolor="white",
    )
    panel_title(axes[2], "Annual pair-status totals")
    axes[2].set_ylabel("Records")
    axes[2].tick_params(axis="x", rotation=18)
    axes[2].grid(axis="y", alpha=0.25, linestyle="--")

    month_index = pd.PeriodIndex(monthly_all_present.index, freq="M").to_timestamp()
    axes[3].bar(month_index, monthly_all_present.values * 100.0, width=20, color="#10b981")
    axes[3].plot(month_index, monthly_all_present.values * 100.0, color="#047857", linewidth=1.5)
    axes[3].set_ylim(0, 105)
    panel_title(axes[3], "Monthly all-present ratio")
    axes[3].set_ylabel("Percent")
    format_month_axis(axes[3])

    return finish(fig, out_path, STAGE_TITLES["A"])


def plot_stage_b(overwrite: bool) -> Path:
    out_dir = OUT_ROOT / "stage_a_e_figures" / str(YEAR)
    out_path = out_dir / "stageB_sampling_overview_2007.png"
    if out_path.exists() and not overwrite:
        return out_path

    root = OUT_ROOT / "calipso_sampling_mask" / str(YEAR)
    files = sorted(root.glob("CALIPSO_sampling_mask_*.nc"))
    if not files:
        raise FileNotFoundError(f"No sampling mask files under {root}")

    lat, lon = nc_coords(files[0])
    sample_file = root / f"CALIPSO_sampling_mask_{SAMPLE_DAY:%Y%m%d}.nc"
    if not sample_file.exists():
        sample_file = files[0]

    sample_mask = nc2d(sample_file, "sampled_mask")
    sample_count = nc2d(sample_file, "sample_count").astype(np.float32)
    sample_count[sample_count <= 0] = np.nan

    day_list = []
    sampled_grids = []
    sampled_profiles = []
    for path in files:
        day = extract_day(path.name)
        mask = nc2d(path, "sampled_mask")
        count = nc2d(path, "sample_count")
        day_list.append(day)
        sampled_grids.append(int(np.nansum(mask > 0)))
        sampled_profiles.append(float(np.nansum(np.where(count > 0, count, 0))))

    fig = plt.figure(figsize=(16, 10), constrained_layout=True)
    ax1 = geo_ax(fig, 221)
    ax2 = geo_ax(fig, 222)
    ax3 = fig.add_subplot(223)
    ax4 = fig.add_subplot(224)

    mask_cmap = ListedColormap(["#f3f4f6", "#0f766e"])
    mask_norm = BoundaryNorm([-0.5, 0.5, 1.5], mask_cmap.N)
    m1 = draw_map(ax1, lon, lat, sample_mask, f"Sampled mask on {extract_day(sample_file.name):%Y-%m-%d}", cmap=mask_cmap, norm=mask_norm)
    m2 = draw_map(
        ax2,
        lon,
        lat,
        sample_count,
        f"Profile count on {extract_day(sample_file.name):%Y-%m-%d}",
        cmap="YlOrRd",
        norm=LogNorm(vmin=1, vmax=max(2, float(np.nanmax(sample_count)))),
    )
    fig.colorbar(m1, ax=ax1, shrink=0.76, pad=0.02)
    fig.colorbar(m2, ax=ax2, shrink=0.76, pad=0.02)

    ax3.plot(day_list, sampled_grids, color="#1d4ed8", linewidth=1.5)
    ax3.fill_between(day_list, sampled_grids, color="#93c5fd", alpha=0.35)
    panel_title(ax3, "Daily sampled 1-degree grids")
    ax3.set_ylabel("Grid count")
    format_month_axis(ax3)

    ax4.plot(day_list, sampled_profiles, color="#f97316", linewidth=1.5)
    ax4.fill_between(day_list, sampled_profiles, color="#fdba74", alpha=0.35)
    panel_title(ax4, "Daily CALIPSO profiles on sampled grids")
    ax4.set_ylabel("Profile count")
    format_month_axis(ax4)

    return finish(fig, out_path, STAGE_TITLES["B"])


def plot_stage_c(overwrite: bool) -> Path:
    out_dir = OUT_ROOT / "stage_a_e_figures" / str(YEAR)
    out_path = out_dir / "stageC_subset_overview_2007.png"
    if out_path.exists() and not overwrite:
        return out_path

    derived_path = find_derived_netcdf(OUT_ROOT / "myd08_d3_derived", SAMPLE_DAY)
    subset_path = OUT_ROOT / "myd08_d3_calipso_subset" / str(YEAR) / f"MYD08_D3_A{SAMPLE_DAY:%Y%j}_calipso_subset.nc"
    lat, lon = nc_coords(derived_path)

    tau_global = nc2d(derived_path, "tau_1l").astype(np.float32)
    re_global = nc2d(derived_path, "re_1l").astype(np.float32)
    qc_global = nc2d(derived_path, "qc_valid_1l")
    tau_global[qc_global <= 0] = np.nan
    re_global[qc_global <= 0] = np.nan

    tau_subset = nc2d(subset_path, "tau_1l").astype(np.float32)
    re_subset = nc2d(subset_path, "re_1l").astype(np.float32)
    sampled_mask = nc2d(subset_path, "sampled_mask")
    tau_subset[sampled_mask <= 0] = np.nan
    re_subset[sampled_mask <= 0] = np.nan

    fig = plt.figure(figsize=(16, 10), constrained_layout=True)
    ax1 = geo_ax(fig, 221)
    ax2 = geo_ax(fig, 222)
    ax3 = geo_ax(fig, 223)
    ax4 = geo_ax(fig, 224)

    tau_max = np.nanpercentile(tau_global, 95)
    re_max = np.nanpercentile(re_global, 95)
    m1 = draw_map(ax1, lon, lat, tau_global, "Global tau_1l", cmap="YlGnBu", vmin=0, vmax=tau_max)
    m2 = draw_map(ax2, lon, lat, tau_subset, "Sampled-grid tau_1l", cmap="YlGnBu", vmin=0, vmax=tau_max)
    m3 = draw_map(ax3, lon, lat, re_global, "Global re_1l", cmap="Spectral_r", vmin=4, vmax=re_max)
    m4 = draw_map(ax4, lon, lat, re_subset, "Sampled-grid re_1l", cmap="Spectral_r", vmin=4, vmax=re_max)
    for ax, mesh in zip([ax1, ax2, ax3, ax4], [m1, m2, m3, m4]):
        fig.colorbar(mesh, ax=ax, shrink=0.74, pad=0.02)

    return finish(fig, out_path, STAGE_TITLES["C"])


def plot_stage_d(overwrite: bool) -> Path:
    out_dir = OUT_ROOT / "stage_a_e_figures" / str(YEAR)
    out_path = out_dir / "stageD_tic_lc_overview_2007.png"
    if out_path.exists() and not overwrite:
        return out_path

    mask_root = OUT_ROOT / "tic_lc_mask" / str(YEAR)
    case_root = OUT_ROOT / "tic_lc_cases" / str(YEAR)
    mask_path = mask_root / f"TIC_LC_mask_{SAMPLE_DAY:%Y%m%d}.nc"
    if not mask_path.exists():
        mask_path = sorted(mask_root.glob("TIC_LC_mask_*.nc"))[0]
    lat, lon = nc_coords(mask_path)
    tic_mask = nc2d(mask_path, "tic_lc_mask")
    profile_count = nc2d(mask_path, "tic_lc_profile_count").astype(np.float32)
    profile_count[profile_count <= 0] = np.nan

    height_bins = np.arange(0.0, 20.5, 0.5)
    tic_top_hist = np.zeros(height_bins.size - 1, dtype=np.int64)
    lc_top_hist = np.zeros(height_bins.size - 1, dtype=np.int64)
    combo_counter: Counter[str] = Counter()
    for path in sorted(case_root.glob("TIC_LC_cases_*.csv")):
        df = pd.read_csv(
            path,
            usecols=["TIC_top_km", "LC_top_km", "TIC_type", "TIC_phase", "LC_type", "LC_phase"],
        )
        tic_top = pd.to_numeric(df["TIC_top_km"], errors="coerce").to_numpy()
        lc_top = pd.to_numeric(df["LC_top_km"], errors="coerce").to_numpy()
        tic_top_hist += np.histogram(tic_top[np.isfinite(tic_top)], bins=height_bins)[0]
        lc_top_hist += np.histogram(lc_top[np.isfinite(lc_top)], bins=height_bins)[0]
        combo = (
            "TIC(T" + df["TIC_type"].astype(str) + ",P" + df["TIC_phase"].astype(str) + ")"
            + " + LC(T" + df["LC_type"].astype(str) + ",P" + df["LC_phase"].astype(str) + ")"
        )
        combo_counter.update(combo.value_counts().to_dict())

    fig = plt.figure(figsize=(16, 10), constrained_layout=True)
    ax1 = geo_ax(fig, 221)
    ax2 = geo_ax(fig, 222)
    ax3 = fig.add_subplot(223)
    ax4 = fig.add_subplot(224)

    mask_cmap = ListedColormap(["#f8fafc", "#7c3aed"])
    mask_norm = BoundaryNorm([-0.5, 0.5, 1.5], mask_cmap.N)
    m1 = draw_map(ax1, lon, lat, tic_mask, f"TIC-LC mask on {extract_day(mask_path.name):%Y-%m-%d}", cmap=mask_cmap, norm=mask_norm)
    m2 = draw_map(
        ax2,
        lon,
        lat,
        profile_count,
        f"TIC-LC profile count on {extract_day(mask_path.name):%Y-%m-%d}",
        cmap="magma",
        norm=LogNorm(vmin=1, vmax=max(2, float(np.nanmax(profile_count)))),
    )
    fig.colorbar(m1, ax=ax1, shrink=0.76, pad=0.02)
    fig.colorbar(m2, ax=ax2, shrink=0.76, pad=0.02)

    centers = 0.5 * (height_bins[:-1] + height_bins[1:])
    ax3.step(centers, tic_top_hist, where="mid", color="#7c3aed", linewidth=2, label="TIC top height")
    ax3.step(centers, lc_top_hist, where="mid", color="#f97316", linewidth=2, label="LC top height")
    panel_title(ax3, "Annual height distribution")
    ax3.set_xlabel("Height (km)")
    ax3.set_ylabel("Profile count")
    ax3.legend(frameon=False)
    ax3.grid(alpha=0.25, linestyle="--")

    top_combo = combo_counter.most_common(10)
    labels = [item[0] for item in top_combo][::-1]
    values = [item[1] for item in top_combo][::-1]
    ax4.barh(labels, values, color="#0ea5e9")
    panel_title(ax4, "Top TIC-LC class/phase combinations")
    ax4.set_xlabel("Case count")
    ax4.grid(axis="x", alpha=0.25, linestyle="--")

    return finish(fig, out_path, STAGE_TITLES["D"])


def plot_stage_e(overwrite: bool) -> Path:
    out_dir = OUT_ROOT / "stage_a_e_figures" / str(YEAR)
    out_path = out_dir / "stageE_delivery_overview_2007.png"
    if out_path.exists() and not overwrite:
        return out_path

    root = OUT_ROOT / "ma_delivery" / str(YEAR)
    files = sorted(root.glob("ma_delivery_*.csv"))
    if not files:
        raise FileNotFoundError(f"No delivery files under {root}")

    cot_bins = np.geomspace(1e-3, 10, 42)
    cer_bins = np.linspace(0, 120, 41)
    cot_hist = np.zeros(cot_bins.size - 1, dtype=np.int64)
    cer_hist = np.zeros(cer_bins.size - 1, dtype=np.int64)
    cot_x: list[np.ndarray] = []
    cot_y: list[np.ndarray] = []
    cer_x: list[np.ndarray] = []
    cer_y: list[np.ndarray] = []
    day_list = []
    row_count = []
    monthly_qc: defaultdict[str, Counter[str]] = defaultdict(Counter)

    usecols = [
        "date",
        "TIC_COT",
        "TIC_CER",
        "LC_COT_active",
        "LC_CER_active",
        "MODIS_COT_LC",
        "MODIS_CER_LC",
        "TIC_COT_bin_count",
        "TIC_COT_valid_bin_count",
        "TIC_COT_positive_bin_count",
    ]
    for path in files:
        df = pd.read_csv(path, usecols=usecols)
        day = extract_day(path.name)
        day_list.append(day)
        row_count.append(len(df))

        tic_cot = pd.to_numeric(df["TIC_COT"], errors="coerce").to_numpy()
        tic_cer = pd.to_numeric(df["TIC_CER"], errors="coerce").to_numpy()
        cot_hist += np.histogram(tic_cot[np.isfinite(tic_cot) & (tic_cot > 0)], bins=cot_bins)[0]
        cer_hist += np.histogram(tic_cer[np.isfinite(tic_cer) & (tic_cer > 0)], bins=cer_bins)[0]

        cot_pair = df[["LC_COT_active", "MODIS_COT_LC"]].apply(pd.to_numeric, errors="coerce")
        cot_pair = cot_pair[(cot_pair["LC_COT_active"] > 0) & (cot_pair["MODIS_COT_LC"] > 0)]
        if not cot_pair.empty:
            cot_pair = cot_pair.sample(n=min(250, len(cot_pair)), random_state=7)
            cot_x.append(cot_pair["LC_COT_active"].to_numpy())
            cot_y.append(cot_pair["MODIS_COT_LC"].to_numpy())

        cer_pair = df[["LC_CER_active", "MODIS_CER_LC"]].apply(pd.to_numeric, errors="coerce")
        cer_pair = cer_pair[(cer_pair["LC_CER_active"] > 0) & (cer_pair["MODIS_CER_LC"] > 0)]
        if not cer_pair.empty:
            cer_pair = cer_pair.sample(n=min(250, len(cer_pair)), random_state=11)
            cer_x.append(cer_pair["LC_CER_active"].to_numpy())
            cer_y.append(cer_pair["MODIS_CER_LC"].to_numpy())

        bc = pd.to_numeric(df["TIC_COT_bin_count"], errors="coerce").fillna(0).to_numpy()
        vc = pd.to_numeric(df["TIC_COT_valid_bin_count"], errors="coerce").fillna(0).to_numpy()
        pc = pd.to_numeric(df["TIC_COT_positive_bin_count"], errors="coerce").fillna(0).to_numpy()
        labels = np.where(
            bc <= 0,
            "no_overlap",
            np.where(vc <= 0, "no_valid_bin", np.where(pc <= 0, "positive_free", "positive_cod")),
        )
        monthly_qc[f"{day:%Y-%m}"].update(Counter(labels))

    cot_x_all = np.concatenate(cot_x) if cot_x else np.array([np.nan])
    cot_y_all = np.concatenate(cot_y) if cot_y else np.array([np.nan])
    cer_x_all = np.concatenate(cer_x) if cer_x else np.array([np.nan])
    cer_y_all = np.concatenate(cer_y) if cer_y else np.array([np.nan])

    fig, axes = plt.subplots(2, 3, figsize=(18, 11), constrained_layout=True)
    ax1, ax2, ax3, ax4, ax5, ax6 = axes.ravel()

    hb1 = ax1.hexbin(cot_x_all, cot_y_all, gridsize=42, bins="log", cmap="viridis", mincnt=1)
    ax1.plot([1e-3, 100], [1e-3, 100], linestyle="--", color="#ef4444", linewidth=1)
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xlim(1e-3, 100)
    ax1.set_ylim(1e-3, 100)
    panel_title(ax1, "LC COT: active vs MODIS")
    ax1.set_xlabel("LC_COT_active")
    ax1.set_ylabel("MODIS_COT_LC")
    fig.colorbar(hb1, ax=ax1, shrink=0.82, pad=0.02)

    hb2 = ax2.hexbin(cer_x_all, cer_y_all, gridsize=42, bins="log", cmap="plasma", mincnt=1)
    ax2.plot([0, 100], [0, 100], linestyle="--", color="#ef4444", linewidth=1)
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 100)
    panel_title(ax2, "LC CER: active vs MODIS")
    ax2.set_xlabel("LC_CER_active")
    ax2.set_ylabel("MODIS_CER_LC")
    fig.colorbar(hb2, ax=ax2, shrink=0.82, pad=0.02)

    ax3.plot(day_list, row_count, color="#1d4ed8", linewidth=1.5)
    ax3.fill_between(day_list, row_count, color="#93c5fd", alpha=0.35)
    panel_title(ax3, "Daily delivery row count")
    ax3.set_ylabel("Rows")
    format_month_axis(ax3)

    cot_centers = np.sqrt(cot_bins[:-1] * cot_bins[1:])
    cer_centers = 0.5 * (cer_bins[:-1] + cer_bins[1:])
    ax4.step(cot_centers, cot_hist, where="mid", color="#7c3aed", linewidth=2)
    ax4.set_xscale("log")
    panel_title(ax4, "Annual TIC_COT distribution")
    ax4.set_xlabel("TIC_COT")
    ax4.set_ylabel("Count")
    ax4.grid(alpha=0.25, linestyle="--")

    ax5.step(cer_centers, cer_hist, where="mid", color="#f97316", linewidth=2)
    panel_title(ax5, "Annual TIC_CER distribution")
    ax5.set_xlabel("TIC_CER")
    ax5.set_ylabel("Count")
    ax5.grid(alpha=0.25, linestyle="--")

    months = sorted(monthly_qc)
    qc_labels = ["no_overlap", "no_valid_bin", "positive_free", "positive_cod"]
    qc_colors = ["#94a3b8", "#f59e0b", "#f97316", "#10b981"]
    bottom = np.zeros(len(months), dtype=float)
    month_ts = [pd.Timestamp(f"{m}-01") for m in months]
    for label, color in zip(qc_labels, qc_colors):
        values = []
        for month in months:
            total = sum(monthly_qc[month].values()) or 1
            values.append(monthly_qc[month][label] / total * 100.0)
        ax6.bar(month_ts, values, bottom=bottom, width=20, label=label, color=color)
        bottom += np.asarray(values)
    panel_title(ax6, "Monthly TIC_COT QA share")
    ax6.set_ylabel("Percent")
    ax6.set_ylim(0, 100)
    format_month_axis(ax6)
    ax6.legend(loc="upper right", fontsize=8, frameon=False)

    return finish(fig, out_path, STAGE_TITLES["E"])


def mermaid(flow_name: str, input_text: str, process_text: str, output_text: str, downstream_text: str) -> str:
    return f"""### {flow_name}

```mermaid
%%{{init: {{'theme': 'base', 'themeVariables': {{ 'fontSize': '22px' }} }} }}%%
flowchart TD
    A["Input: {input_text}"] --> B["Process: {process_text}"]
    B --> C["Output: {output_text}"]
    C --> D["Downstream: {downstream_text}"]
    classDef input fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111827;
    classDef process fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111827;
    classDef output fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111827;
    classDef downstream fill:#ffedd5,stroke:#ea580c,stroke-width:2px,color:#111827;
    class A input;
    class B process;
    class C output;
    class D downstream;
```
"""


def write_gallery(figures: list[Path]) -> Path:
    out_dir = OUT_ROOT / "stage_a_e_figures" / str(YEAR)
    gallery_path = out_dir / "stage_a_e_figure_gallery_2007.md"
    text = f"""# 2007 Stage A-E Figure Gallery

This gallery collects one summary figure for each processing stage and adds a compact flowchart for the same stage.

{mermaid("Stage A", "G-drive active-product folders", "Orbit-key matching and status tagging", "Annual active-product catalog CSV", "Feeds Stage B, D and E source lookup")}
![Stage A](stageA_catalog_overview_2007.png)

{mermaid("Stage B", "Stage A catalog + CLDCLASS orbit files", "Project CALIPSO footprints to 1-degree grid", "Daily sampled_mask/sample_count NetCDF", "Provides sampled grids for Stage C")}
![Stage B](stageB_sampling_overview_2007.png)

{mermaid("Stage C", "Daily MYD08 derived fields + Stage B mask", "Keep only CALIPSO-sampled 1-degree MODIS cells", "Daily MODIS subset NetCDF", "Feeds Stage E passive-variable join")}
![Stage C](stageC_subset_overview_2007.png)

{mermaid("Stage D", "Stage A catalog + CLDCLASS profiles", "Identify TIC-LC geometry and grid mapping", "Daily TIC-LC mask NetCDF + case CSV", "Feeds Stage E active retrieval extraction")}
![Stage D](stageD_tic_lc_overview_2007.png)

{mermaid("Stage E", "Stage D cases + FLXHR/CWC-RO + Stage C subset", "Extract active COT/CER and join MODIS variables", "ma_delivery daily CSV", "Supports later TIC SWRF bias / Nd / albedo analysis")}
![Stage E](stageE_delivery_overview_2007.png)

## Total Flowchart

```mermaid
%%{{init: {{'theme': 'base', 'themeVariables': {{ 'fontSize': '22px' }} }} }}%%
flowchart TD
    A["Input: CloudSat/CALIPSO active products + MYD08 daily derived fields"] --> B["Stage A: annual orbit catalog"]
    B --> C["Stage B: daily CALIPSO sampling mask"]
    C --> D["Stage C: daily MODIS sampled-grid subset"]
    B --> E["Stage D: daily TIC-LC screening"]
    D --> F["Stage E: final joined delivery table"]
    E --> F
    F --> G["Downstream: daily 1-degree CALIPSO-sampled analysis set"]
    classDef input fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111827;
    classDef process fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111827;
    classDef output fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111827;
    classDef downstream fill:#ffedd5,stroke:#ea580c,stroke-width:2px,color:#111827;
    class A input;
    class B,C,D,E,F process;
    class G downstream;
```

## Generated Files

{chr(10).join(f"- `{path.name}`" for path in figures)}
"""
    gallery_path.write_text(text, encoding="utf-8")
    return gallery_path


def main():
    parser = argparse.ArgumentParser(description="Plot 2007 Stage A-E diagnostics and write a gallery markdown.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing figures.")
    args = parser.parse_args()

    figures = [
        plot_stage_a(args.overwrite),
        plot_stage_b(args.overwrite),
        plot_stage_c(args.overwrite),
        plot_stage_d(args.overwrite),
        plot_stage_e(args.overwrite),
    ]
    gallery = write_gallery(figures)
    print("Generated:")
    for path in figures + [gallery]:
        print(path)


if __name__ == "__main__":
    main()
