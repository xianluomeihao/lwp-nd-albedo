#!/usr/bin/env python
"""
Batch processor for MYD08_D3 daily L3 files.

This script derives:
- LWP from the MODIS liquid cloud water path field
- Nd from liquid cloud optical thickness and effective radius
- Cloud albedo from optical thickness

It is intentionally L3-based for the current workflow. Using L3 mean re and
tau in the nonlinear Nd formula introduces Jensen-type bias, but that matches
the current project requirement to work from already-downloaded L3 data.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import numpy as np
from netCDF4 import Dataset, date2num


DEFAULT_ND_ALPHA = 1.4067e-5
LEGACY_ND_ALPHA = 1.37e-5
DEFAULT_GAMMA = 7.7
ND_MAX_CM3 = 1500.0  # Physical upper bound; higher values are likely L3 artefacts
TIME_UNITS = "days since 1970-01-01 00:00:00"
TIME_CALENDAR = "standard"


VARIABLE_GROUPS = {
    "liquid": {
        "re": "Cloud_Effective_Radius_Liquid_Mean",
        "tau": "Cloud_Optical_Thickness_Liquid_Mean",
        "lwp": "Cloud_Water_Path_Liquid_Mean",
        "rf": "Cloud_Retrieval_Fraction_Liquid",
    },
    "1l": {
        "re": "Cloud_Effective_Radius_1L_Liquid_Mean",
        "tau": "Cloud_Optical_Thickness_1L_Liquid_Mean",
        "lwp": "Cloud_Water_Path_1L_Liquid_Mean",
        "rf": "Cloud_Retrieval_Fraction_1L_Liquid",
    },
}


@dataclass(frozen=True)
class ProcessingConfig:
    nd_alpha: float
    nd_alpha_legacy: float
    gamma: float
    nd_max_cm3: float
    tau_min: float
    tau_max: float
    re_min_um: float
    re_max_um: float
    lwp_min: float
    rf_min: float
    overwrite: bool


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Process MYD08_D3 daily L3 HDF files into derived NetCDF outputs."
    )
    parser.add_argument(
        "--input-root",
        type=Path,
        default=Path(r"H:\MYD"),
        help="Root directory containing year subdirectories with MYD08_D3 files.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_derived"),
        help="Directory where derived daily NetCDF files will be written.",
    )
    parser.add_argument(
        "--single-file",
        type=Path,
        default=None,
        help="Process a single HDF file instead of scanning --input-root by year.",
    )
    parser.add_argument("--year-start", type=int, default=2007, help="First year to process.")
    parser.add_argument("--year-end", type=int, default=2017, help="Last year to process.")
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on the total number of files to process.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only enumerate matching files and planned outputs without processing.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing output files. Default behavior is skip existing files.",
    )
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="Stop immediately on the first file-processing error.",
    )
    parser.add_argument(
        "--nd-alpha",
        type=float,
        default=DEFAULT_ND_ALPHA,
        help=(
            "Nd coefficient alpha in Nd[m^-3] = alpha * sqrt(tau) * re_m^(-2.5). "
            f"Default {DEFAULT_ND_ALPHA:.4e}. Legacy-compatible value: {LEGACY_ND_ALPHA:.4e}."
        ),
    )
    parser.add_argument(
        "--nd-max",
        type=float,
        default=ND_MAX_CM3,
        help=f"Upper physical bound for Nd in cm-3. Values above this are set to NaN. Default {ND_MAX_CM3}.",
    )
    parser.add_argument(
        "--gamma",
        type=float,
        default=DEFAULT_GAMMA,
        help=f"Cloud albedo gamma in A = tau / (tau + gamma). Default {DEFAULT_GAMMA}.",
    )
    parser.add_argument("--tau-min", type=float, default=0.0, help="Minimum valid tau.")
    parser.add_argument("--tau-max", type=float, default=150.0, help="Maximum valid tau (MODIS valid_range upper bound).")
    parser.add_argument("--re-min-um", type=float, default=4.0, help="Minimum valid re in um (MODIS valid_range lower bound).")
    parser.add_argument("--re-max-um", type=float, default=30.0, help="Maximum valid re in um.")
    parser.add_argument("--lwp-min", type=float, default=0.0, help="Minimum valid LWP in g m-2.")
    parser.add_argument(
        "--rf-min",
        type=float,
        default=0.1,
        help="Minimum retrieval fraction required for a valid grid cell.",
    )
    return parser.parse_args()


def ensure_year_range(year_start: int, year_end: int) -> None:
    if year_end < year_start:
        raise ValueError(f"year_end ({year_end}) must be >= year_start ({year_start}).")


def discover_input_files(input_root: Path, year_start: int, year_end: int) -> list[Path]:
    files: list[Path] = []
    for year in range(year_start, year_end + 1):
        year_dir = input_root / str(year)
        if not year_dir.exists():
            print(f"[WARN] Missing year directory: {year_dir}", file=sys.stderr)
            continue
        files.extend(sorted(year_dir.glob("MYD08_D3.A*.hdf")))
    return files


def parse_acquisition_datetime(input_path: Path) -> datetime:
    try:
        date_token = input_path.name.split(".")[1]
    except IndexError as exc:
        raise ValueError(f"Unexpected file name format: {input_path.name}") from exc
    if not date_token.startswith("A") or len(date_token) != 8:
        raise ValueError(f"Unexpected acquisition token: {date_token}")
    return datetime.strptime(date_token[1:], "%Y%j")


def output_path_for(input_path: Path, output_root: Path) -> Path:
    year_dir = output_root / input_path.parent.name
    return year_dir / f"{input_path.stem}_derived.nc"


def read_scaled_array(ds: Dataset, var_name: str) -> np.ndarray:
    """Read an HDF variable, mask fill/out-of-range values, then apply scaling.

    MODIS HDF-EOS convention: valid_range is stored in raw (unscaled) units,
    so the range check is performed BEFORE applying scale_factor/add_offset.
    This differs from the CF convention where valid_range applies to scaled values.
    """
    if var_name not in ds.variables:
        raise KeyError(f"Variable not found: {var_name}")
    var = ds.variables[var_name]
    raw = np.asarray(var[:], dtype=np.float32)
    fill_value = getattr(var, "_FillValue", None)
    if fill_value is not None:
        raw[raw == fill_value] = np.nan

    valid_range = getattr(var, "valid_range", None)
    if valid_range is not None and len(valid_range) == 2:
        low = float(valid_range[0])
        high = float(valid_range[1])
        invalid = (~np.isnan(raw)) & ((raw < low) | (raw > high))
        raw[invalid] = np.nan

    scale_factor = float(getattr(var, "scale_factor", 1.0))
    add_offset = float(getattr(var, "add_offset", 0.0))
    return raw * scale_factor + add_offset


def build_qc_mask(
    re_um: np.ndarray,
    tau: np.ndarray,
    lwp: np.ndarray,
    retrieval_fraction: np.ndarray,
    cfg: ProcessingConfig,
) -> np.ndarray:
    mask = np.isfinite(re_um) & np.isfinite(tau) & np.isfinite(lwp) & np.isfinite(retrieval_fraction)
    mask &= tau > cfg.tau_min
    mask &= tau < cfg.tau_max
    mask &= re_um > cfg.re_min_um
    mask &= re_um < cfg.re_max_um
    mask &= lwp > cfg.lwp_min
    mask &= retrieval_fraction > cfg.rf_min
    return mask


def mask_invalid(data: np.ndarray, mask: np.ndarray) -> np.ndarray:
    out = np.array(data, dtype=np.float32, copy=True)
    out[~mask] = np.nan
    return out


def calc_nd_cm3(
    tau: np.ndarray, re_um: np.ndarray, alpha: float, f_ad: float, nd_max: float
) -> np.ndarray:
    re_m = re_um.astype(np.float64) * 1e-6
    nd_m3 = alpha * np.sqrt(f_ad) * np.sqrt(tau.astype(np.float64)) * np.power(re_m, -2.5)
    nd_cm3 = (nd_m3 / 1e6).astype(np.float32)
    nd_cm3[nd_cm3 > nd_max] = np.nan
    return nd_cm3


def calc_albedo(tau: np.ndarray, gamma: float) -> np.ndarray:
    return (tau / (tau + gamma)).astype(np.float32)


def create_float_var(ds: Dataset, name: str, long_name: str, units: str) -> any:
    var = ds.createVariable(
        name,
        "f4",
        ("time", "lat", "lon"),
        zlib=True,
        complevel=4,
        shuffle=True,
        fill_value=np.float32(np.nan),
    )
    var.long_name = long_name
    var.units = units
    var.coordinates = "time lat lon"
    return var


def create_qc_var(ds: Dataset, name: str, long_name: str) -> any:
    var = ds.createVariable(
        name,
        "u1",
        ("time", "lat", "lon"),
        zlib=True,
        complevel=4,
        shuffle=True,
        fill_value=np.uint8(255),
    )
    var.long_name = long_name
    var.flag_values = np.array([0, 1], dtype=np.uint8)
    var.flag_meanings = "invalid valid"
    var.coordinates = "time lat lon"
    return var


def write_output_file(
    output_path: Path,
    acquisition_dt: datetime,
    lat: np.ndarray,
    lon: np.ndarray,
    liquid: dict[str, np.ndarray],
    single_layer: dict[str, np.ndarray],
    source_path: Path,
    cfg: ProcessingConfig,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with Dataset(output_path, "w") as out_ds:
        out_ds.createDimension("time", 1)
        out_ds.createDimension("lat", lat.size)
        out_ds.createDimension("lon", lon.size)

        time_var = out_ds.createVariable("time", "f8", ("time",))
        time_var.units = TIME_UNITS
        time_var.calendar = TIME_CALENDAR
        time_var.long_name = "acquisition_date"
        time_var[:] = date2num(acquisition_dt, units=TIME_UNITS, calendar=TIME_CALENDAR)

        lat_var = out_ds.createVariable("lat", "f4", ("lat",))
        lat_var.long_name = "latitude"
        lat_var.units = "degrees_north"
        lat_var[:] = lat.astype(np.float32)

        lon_var = out_ds.createVariable("lon", "f4", ("lon",))
        lon_var.long_name = "longitude"
        lon_var.units = "degrees_east"
        lon_var[:] = lon.astype(np.float32)

        data_specs = [
            ("re_liquid", liquid["re"], "Liquid-cloud effective radius after QC", "um"),
            ("tau_liquid", liquid["tau"], "Liquid-cloud optical thickness after QC", "1"),
            ("lwp_liquid", liquid["lwp"], "Liquid-cloud water path after QC", "g m-2"),
            (
                "retrieval_fraction_liquid",
                liquid["rf"],
                "Liquid-cloud retrieval fraction after QC screening",
                "1",
            ),
            ("albedo_liquid", liquid["albedo"], "Cloud albedo derived from tau_liquid", "1"),
            (
                "nd_liquid_fad1p0",
                liquid["nd_fad1p0"],
                "Nd from liquid-cloud re/tau with f_ad=1.0",
                "cm-3",
            ),
            (
                "nd_liquid_fad0p8",
                liquid["nd_fad0p8"],
                "Nd from liquid-cloud re/tau with f_ad=0.8",
                "cm-3",
            ),
            ("re_1l", single_layer["re"], "Single-layer liquid-cloud effective radius after QC", "um"),
            ("tau_1l", single_layer["tau"], "Single-layer liquid-cloud optical thickness after QC", "1"),
            ("lwp_1l", single_layer["lwp"], "Single-layer liquid-cloud water path after QC", "g m-2"),
            (
                "retrieval_fraction_1l",
                single_layer["rf"],
                "Single-layer liquid-cloud retrieval fraction after QC screening",
                "1",
            ),
            ("albedo_1l", single_layer["albedo"], "Cloud albedo derived from tau_1l", "1"),
            (
                "nd_1l_fad1p0",
                single_layer["nd_fad1p0"],
                "Nd from single-layer liquid-cloud re/tau with f_ad=1.0",
                "cm-3",
            ),
            (
                "nd_1l_fad0p8",
                single_layer["nd_fad0p8"],
                "Nd from single-layer liquid-cloud re/tau with f_ad=0.8",
                "cm-3",
            ),
        ]

        for name, data, long_name, units in data_specs:
            var = create_float_var(out_ds, name, long_name, units)
            var[0, :, :] = data

        qc_liquid = create_qc_var(out_ds, "qc_valid_liquid", "QC validity mask for liquid-cloud fields")
        qc_liquid[0, :, :] = liquid["qc"].astype(np.uint8)

        qc_1l = create_qc_var(out_ds, "qc_valid_1l", "QC validity mask for single-layer liquid-cloud fields")
        qc_1l[0, :, :] = single_layer["qc"].astype(np.uint8)

        out_ds.title = "Derived LWP, Nd, and cloud albedo from MYD08_D3 daily L3 data"
        out_ds.summary = (
            "Primary output uses standard liquid-cloud variables. Single-layer liquid-cloud "
            "variables are included as a comparison product."
        )
        out_ds.source_product = "MYD08_D3 Collection 6.1"
        out_ds.source_input_file = str(source_path)
        out_ds.history = f"Created {datetime.now(timezone.utc).isoformat(timespec='seconds')}"
        out_ds.Conventions = "CF-1.8"
        out_ds.note_l3_bias = (
            "Derived Nd uses L3 mean re and tau. This introduces Jensen-type bias for nonlinear transforms."
        )
        out_ds.scale_rule = "physical_value = raw_value * scale_factor + add_offset"
        out_ds.nd_formula = "Nd[m^-3] = alpha * sqrt(f_ad) * sqrt(tau) * re_m^(-2.5)"
        out_ds.nd_alpha_default = cfg.nd_alpha
        out_ds.nd_alpha_legacy = cfg.nd_alpha_legacy
        out_ds.nd_alpha_note = (
            "Default alpha=1.4067e-5 corresponds to k=0.8, Q_ext=2, rho_w=1000 kg m^-3, "
            "c_w=2.0e-6. Legacy alpha=1.37e-5 implies c_w~=1.9e-6."
        )
        out_ds.albedo_formula = "A = tau / (tau + gamma)"
        out_ds.albedo_gamma = cfg.gamma
        out_ds.qc_rule = (
            f"tau>{cfg.tau_min}, tau<{cfg.tau_max}, re>{cfg.re_min_um} um, re<{cfg.re_max_um} um, "
            f"LWP>{cfg.lwp_min} g m-2, retrieval_fraction>{cfg.rf_min}, "
            f"Nd<={cfg.nd_max_cm3} cm-3"
        )


def process_file(input_path: Path, output_path: Path, cfg: ProcessingConfig) -> None:
    if output_path.exists() and not cfg.overwrite:
        raise FileExistsError(f"Output exists: {output_path}")

    acquisition_dt = parse_acquisition_datetime(input_path)

    with Dataset(input_path) as ds:
        ds.set_auto_maskandscale(False)
        lat = read_scaled_array(ds, "YDim")
        lon = read_scaled_array(ds, "XDim")

        group_outputs: dict[str, dict[str, np.ndarray]] = {}
        for group_name, source_vars in VARIABLE_GROUPS.items():
            re_um = read_scaled_array(ds, source_vars["re"])
            tau = read_scaled_array(ds, source_vars["tau"])
            lwp = read_scaled_array(ds, source_vars["lwp"])
            rf = read_scaled_array(ds, source_vars["rf"])

            qc = build_qc_mask(re_um, tau, lwp, rf, cfg)

            re_masked = mask_invalid(re_um, qc)
            tau_masked = mask_invalid(tau, qc)
            lwp_masked = mask_invalid(lwp, qc)
            rf_masked = mask_invalid(rf, qc)
            albedo = calc_albedo(tau_masked, cfg.gamma)
            nd_fad1p0 = calc_nd_cm3(tau_masked, re_masked, cfg.nd_alpha, 1.0, cfg.nd_max_cm3)
            nd_fad0p8 = calc_nd_cm3(tau_masked, re_masked, cfg.nd_alpha, 0.8, cfg.nd_max_cm3)

            group_outputs[group_name] = {
                "re": re_masked,
                "tau": tau_masked,
                "lwp": lwp_masked,
                "rf": rf_masked,
                "albedo": albedo,
                "nd_fad1p0": nd_fad1p0,
                "nd_fad0p8": nd_fad0p8,
                "qc": qc,
            }

    write_output_file(
        output_path=output_path,
        acquisition_dt=acquisition_dt,
        lat=lat,
        lon=lon,
        liquid=group_outputs["liquid"],
        single_layer=group_outputs["1l"],
        source_path=input_path,
        cfg=cfg,
    )


def write_error_log(output_root: Path, errors: list[str]) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_path = output_root / f"processing_errors_{timestamp}.log"
    output_root.mkdir(parents=True, exist_ok=True)
    log_path.write_text("\n".join(errors) + "\n", encoding="utf-8")
    return log_path


def iter_selected_files(files: list[Path], limit: int | None) -> Iterable[Path]:
    if limit is None:
        yield from files
        return
    yield from files[:limit]


def main() -> int:
    args = parse_args()

    cfg = ProcessingConfig(
        nd_alpha=args.nd_alpha,
        nd_alpha_legacy=LEGACY_ND_ALPHA,
        gamma=args.gamma,
        nd_max_cm3=args.nd_max,
        tau_min=args.tau_min,
        tau_max=args.tau_max,
        re_min_um=args.re_min_um,
        re_max_um=args.re_max_um,
        lwp_min=args.lwp_min,
        rf_min=args.rf_min,
        overwrite=args.overwrite,
    )

    # ---------- resolve input file list ----------
    if args.single_file is not None:
        if not args.single_file.exists():
            print(f"[ERROR] File not found: {args.single_file}", file=sys.stderr)
            return 1
        selected_files = [args.single_file]
    else:
        ensure_year_range(args.year_start, args.year_end)
        files = discover_input_files(args.input_root, args.year_start, args.year_end)
        selected_files = list(iter_selected_files(files, args.limit))

    if not selected_files:
        print("[ERROR] No input files found for the requested range.", file=sys.stderr)
        return 1

    print(
        f"Discovered {len(selected_files)} files under {args.input_root} "
        f"for years {args.year_start}-{args.year_end}."
    )

    if args.dry_run:
        for input_path in selected_files[:10]:
            print(f"[DRY-RUN] {input_path} -> {output_path_for(input_path, args.output_root)}")
        if len(selected_files) > 10:
            print(f"[DRY-RUN] ... {len(selected_files) - 10} more files omitted")
        return 0

    processed = 0
    skipped = 0
    errors: list[str] = []

    for index, input_path in enumerate(selected_files, start=1):
        output_path = output_path_for(input_path, args.output_root)
        if output_path.exists() and not args.overwrite:
            skipped += 1
            print(f"[{index}/{len(selected_files)}] SKIP {input_path.name} (output exists)")
            continue

        print(f"[{index}/{len(selected_files)}] PROCESS {input_path.name}")
        try:
            process_file(input_path, output_path, cfg)
            processed += 1
        except Exception as exc:  # noqa: BLE001
            message = f"{input_path}: {exc}"
            errors.append(message)
            print(f"[ERROR] {message}", file=sys.stderr)
            if args.fail_fast:
                break

    print(f"Finished. processed={processed}, skipped={skipped}, failed={len(errors)}")

    if errors:
        log_path = write_error_log(args.output_root, errors)
        print(f"Error log written to: {log_path}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
