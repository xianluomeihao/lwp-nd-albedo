#!/usr/bin/env python
"""
Shared utilities for the CALIPSO / CloudSat active-product workflow.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterable

import numpy as np
from netCDF4 import Dataset, date2num


DEFAULT_HDF4_DLL_DIR = Path(r"D:\pyproject\toa\tmp_hdf4dlls")
DEFAULT_CLDCLASS_ROOT = Path(r"G:\2BCLDCLASS_LIDAR")
DEFAULT_CWC_RO_ROOT = Path(r"G:\2B-CWC-RO.P1_R05")
DEFAULT_FLXHR_ROOT = Path(r"G:\2B-FLXHR-LIDAR.P2_R05")
DEFAULT_MODIS_SOURCE_ROOT = Path(r"D:\pyproject\lwp-nd-albedo\data")
DEFAULT_MODIS_DERIVED_ROOT = Path(r"D:\pyproject\lwp-nd-albedo\output\myd08_d3_derived")

TIME_UNITS = "days since 1970-01-01 00:00:00"
TIME_CALENDAR = "standard"

GRID_LAT = np.arange(89.5, -90.0, -1.0, dtype=np.float32)
GRID_LON = np.arange(-179.5, 180.0, 1.0, dtype=np.float32)

LOW_CLOUD_TYPES = {4, 5, 6}
OPTIONAL_LOW_CLOUD_TYPES = {7}
TIC_CLOUD_TYPE = 1
LOW_CLOUD_PHASE = 3
ICE_PHASE = 1
FLXHR_COD_SCALE = 1000.0

_HDF4_ENV_CONFIGURED = False
_HDF4_DLL_PATH: str | None = None
_HDF4_DLL_HANDLE = None


@dataclass(frozen=True)
class ActiveProductRecord:
    date: str
    year: int
    doy: int
    orbit_key: str
    cldclass_file: str
    cwc_ro_file: str
    flxhr_file: str
    pair_status: str


def configure_hdf4_environment(dll_dir: Path | None = None) -> Path | None:
    """Add the HDF4 DLL directory to the process search path on Windows."""
    global _HDF4_ENV_CONFIGURED, _HDF4_DLL_PATH, _HDF4_DLL_HANDLE
    chosen = Path(
        os.environ.get("HDF4_DLL_DIR", str(dll_dir or DEFAULT_HDF4_DLL_DIR))
    )
    chosen_str = str(chosen)
    if _HDF4_ENV_CONFIGURED and _HDF4_DLL_PATH == chosen_str:
        return chosen if chosen.exists() else None
    if os.name != "nt":
        _HDF4_ENV_CONFIGURED = True
        _HDF4_DLL_PATH = chosen_str
        return chosen if chosen.exists() else None
    if not chosen.exists():
        return None
    try:
        _HDF4_DLL_HANDLE = os.add_dll_directory(chosen_str)
    except (AttributeError, FileNotFoundError):
        path_entries = os.environ.get("PATH", "").split(os.pathsep)
        if chosen_str not in path_entries:
            os.environ["PATH"] = chosen_str + os.pathsep + os.environ.get("PATH", "")
    _HDF4_ENV_CONFIGURED = True
    _HDF4_DLL_PATH = chosen_str
    return chosen


def import_pyhdf():
    configure_hdf4_environment()
    from pyhdf import VS
    from pyhdf.HDF import HDF, HC
    from pyhdf.SD import SD, SDC

    return SD, SDC, HDF, HC, VS


def iter_dates(start_date: date, end_date: date) -> Iterable[date]:
    current = start_date
    while current <= end_date:
        yield current
        current += timedelta(days=1)


def parse_date_arg(value: str | None, fallback: date) -> date:
    if value is None:
        return fallback
    return datetime.strptime(value, "%Y%m%d").date()


def orbit_key_from_name(name: str) -> str:
    return name.split("_CS_")[0]


def date_from_orbit_key(orbit_key: str) -> date:
    return datetime.strptime(orbit_key[:7], "%Y%j").date()


def doy_from_date(day: date) -> int:
    return int(day.strftime("%j"))


def pair_status_from_paths(cldclass_file: str, cwc_ro_file: str, flxhr_file: str) -> str:
    missing: list[str] = []
    if not cldclass_file:
        missing.append("cldclass")
    if not cwc_ro_file:
        missing.append("cwc_ro")
    if not flxhr_file:
        missing.append("flxhr")
    return "all_present" if not missing else "missing_" + "_".join(missing)


def list_product_files_for_day(root: Path, product: str, day: date) -> list[Path]:
    if product == "cldclass":
        day_dir = root / f"{day.year:04d}" / day.strftime("%Y_%m_%d")
    elif product in {"cwc_ro", "flxhr"}:
        day_dir = root / f"{day.year:04d}" / day.strftime("%j")
    else:
        raise ValueError(f"Unsupported product: {product}")
    if not day_dir.exists():
        return []
    return sorted(day_dir.glob("*.hdf"))


def build_active_product_records(
    day: date,
    cldclass_root: Path,
    cwc_ro_root: Path,
    flxhr_root: Path,
) -> list[ActiveProductRecord]:
    orbit_map: dict[str, dict[str, str]] = {}

    for path in list_product_files_for_day(cldclass_root, "cldclass", day):
        orbit_key = orbit_key_from_name(path.name)
        orbit_map.setdefault(orbit_key, {})["cldclass_file"] = str(path)

    for path in list_product_files_for_day(cwc_ro_root, "cwc_ro", day):
        orbit_key = orbit_key_from_name(path.name)
        orbit_map.setdefault(orbit_key, {})["cwc_ro_file"] = str(path)

    for path in list_product_files_for_day(flxhr_root, "flxhr", day):
        orbit_key = orbit_key_from_name(path.name)
        orbit_map.setdefault(orbit_key, {})["flxhr_file"] = str(path)

    records: list[ActiveProductRecord] = []
    for orbit_key in sorted(orbit_map):
        paths = orbit_map[orbit_key]
        records.append(
            ActiveProductRecord(
                date=day.strftime("%Y-%m-%d"),
                year=day.year,
                doy=doy_from_date(day),
                orbit_key=orbit_key,
                cldclass_file=paths.get("cldclass_file", ""),
                cwc_ro_file=paths.get("cwc_ro_file", ""),
                flxhr_file=paths.get("flxhr_file", ""),
                pair_status=pair_status_from_paths(
                    paths.get("cldclass_file", ""),
                    paths.get("cwc_ro_file", ""),
                    paths.get("flxhr_file", ""),
                ),
            )
        )
    return records


def legacy_grid_index(lat: float, lon: float) -> tuple[int, int]:
    row_idx = abs(math.floor(float(lat)) - 90) % 180
    col_idx = (math.floor(float(lon)) + 360) % 360
    return int(row_idx), int(col_idx)


def legacy_grid_indices(latitudes: np.ndarray, longitudes: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    lat_arr = np.asarray(latitudes, dtype=np.float64).reshape(-1)
    lon_arr = np.asarray(longitudes, dtype=np.float64).reshape(-1)
    valid = np.isfinite(lat_arr) & np.isfinite(lon_arr)
    valid &= lat_arr >= -90.0
    valid &= lat_arr <= 90.0
    row_idx = np.full(lat_arr.shape, -1, dtype=np.int16)
    col_idx = np.full(lon_arr.shape, -1, dtype=np.int16)
    if np.any(valid):
        row_idx[valid] = np.abs(np.floor(lat_arr[valid]).astype(np.int16) - 90) % 180
        col_idx[valid] = (np.floor(lon_arr[valid]).astype(np.int16) + 360) % 360
    return row_idx, col_idx, valid


def modis_grid_index(lat: float, lon: float) -> tuple[int, int]:
    row_idx = abs(math.floor(float(lat)) - 90) % 180
    col_idx = math.floor(float(lon)) + 180
    col_idx = max(0, min(359, col_idx))
    return int(row_idx), int(col_idx)


def modis_grid_indices(latitudes: np.ndarray, longitudes: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    lat_arr = np.asarray(latitudes, dtype=np.float64).reshape(-1)
    lon_arr = np.asarray(longitudes, dtype=np.float64).reshape(-1)
    valid = np.isfinite(lat_arr) & np.isfinite(lon_arr)
    valid &= lat_arr >= -90.0
    valid &= lat_arr <= 90.0
    valid &= lon_arr >= -180.0
    valid &= lon_arr <= 180.0
    row_idx = np.full(lat_arr.shape, -1, dtype=np.int16)
    col_idx = np.full(lon_arr.shape, -1, dtype=np.int16)
    if np.any(valid):
        row_idx[valid] = np.abs(np.floor(lat_arr[valid]).astype(np.int16) - 90) % 180
        col_idx[valid] = np.floor(lon_arr[valid]).astype(np.int16) + 180
        col_idx[valid] = np.clip(col_idx[valid], 0, 359)
    return row_idx, col_idx, valid


def grid_center_lat(row_idx: int) -> float:
    return float(89.5 - row_idx)


def grid_center_lon(col_idx: int) -> float:
    return float(-179.5 + col_idx)


def read_vdata_field(file_path: Path | str, field_name: str) -> np.ndarray:
    _, _, HDF, HC, _ = import_pyhdf()
    hdf = HDF(str(file_path), HC.READ)
    try:
        vs = hdf.vstart()
        try:
            ref = vs.find(field_name)
            if ref <= 0:
                raise KeyError(f"VData field not found: {field_name}")
            vdata = vs.attach(ref)
            try:
                data = np.asarray(vdata[:])
            finally:
                vdata.detach()
        finally:
            vs.end()
    finally:
        hdf.close()
    return np.asarray(data)


def read_sd_dataset(file_path: Path | str, dataset_name: str) -> np.ndarray:
    SD, SDC, _, _, _ = import_pyhdf()
    sd = SD(str(file_path), SDC.READ)
    try:
        return np.asarray(sd.select(dataset_name)[:])
    finally:
        sd.end()


def apply_sd_scale_offset(raw: np.ndarray, attrs: dict) -> np.ndarray:
    if "factor" in attrs or "offset" in attrs:
        factor = float(attrs.get("factor", 1.0))
        offset = float(attrs.get("offset", 0.0))
        if factor == 0.0:
            raise ValueError("SDS factor must be non-zero")
        return (raw - offset) / factor

    scale_factor = float(attrs.get("scale_factor", 1.0))
    add_offset = float(attrs.get("add_offset", 0.0))
    return raw * scale_factor + add_offset


def read_sd_dataset_scaled(file_path: Path | str, dataset_name: str) -> np.ndarray:
    SD, SDC, _, _, _ = import_pyhdf()
    sd = SD(str(file_path), SDC.READ)
    try:
        ds = sd.select(dataset_name)
        attrs = ds.attributes()
        raw = np.asarray(ds[:], dtype=np.float32)
    finally:
        sd.end()

    fill_value = attrs.get("_FillValue")
    if fill_value is not None:
        raw[raw == float(fill_value)] = np.nan
    valid_range = attrs.get("valid_range")
    if valid_range is not None and len(valid_range) == 2:
        low = float(valid_range[0])
        high = float(valid_range[1])
        invalid = (~np.isnan(raw)) & ((raw < low) | (raw > high))
        raw[invalid] = np.nan
    return apply_sd_scale_offset(raw, attrs)


def roll_columns_to_180(arr: np.ndarray) -> np.ndarray:
    return np.roll(arr, shift=-180, axis=1)


def read_cldclass_fields(file_path: Path | str) -> dict[str, np.ndarray]:
    return {
        "lat": read_vdata_field(file_path, "Latitude").reshape(-1),
        "lon": read_vdata_field(file_path, "Longitude").reshape(-1),
        "dem_elevation": read_vdata_field(file_path, "DEM_elevation").reshape(-1),
        "cloud_layer_type": read_sd_dataset(file_path, "CloudLayerType"),
        "cloud_layer_top": read_sd_dataset(file_path, "CloudLayerTop"),
        "cloud_layer_base": read_sd_dataset(file_path, "CloudLayerBase"),
        "cloud_phase": read_sd_dataset(file_path, "CloudPhase"),
        "cloud_fraction": read_sd_dataset(file_path, "CloudFraction"),
    }


def read_flxhr_fields(file_path: Path | str) -> dict[str, np.ndarray]:
    fd_sw = read_sd_dataset_scaled(file_path, "FD")[0].astype(np.float32)
    fd_nc_sw = read_sd_dataset_scaled(file_path, "FD_NC")[0].astype(np.float32)
    return {
        "lat": read_vdata_field(file_path, "Latitude").reshape(-1),
        "lon": read_vdata_field(file_path, "Longitude").reshape(-1),
        "fd_toa_incoming_solar": read_vdata_field(file_path, "FD_TOA_IncomingSolar").reshape(-1).astype(np.float32) / 10.0,
        "solar_zenith_angle": read_vdata_field(file_path, "Solar_zenith_angle").reshape(-1).astype(np.float32) / 10.0,
        "surface_albedo": read_vdata_field(file_path, "Albedo").reshape(-1).astype(np.float32),
        "height_km": read_sd_dataset(file_path, "Height").astype(np.float32) / 1000.0,
        "cod_sw": read_sd_dataset(file_path, "COD")[0].astype(np.float32),
        "fd_sw": fd_sw,
        "fd_nc_sw": fd_nc_sw,
    }


def sanitize_fd_toa_incoming_solar(
    value: float | np.floating,
    solar_zenith_deg: float | np.floating,
    *,
    daytime_sza_threshold_deg: float = 90.0,
) -> float:
    fd_toa = float(value)
    # fd_toa == 0 is physically equivalent to nighttime (sza >= 90) in FLXHR data:
    # 99.4% of FD=0 cases have FLXHR solar_zenith >= 90°. The remaining 0.6% daytime
    # FD=0 cases are fill/invalid. Either way, zero solar flux is not useful for ACI analysis.
    if not np.isfinite(fd_toa) or fd_toa <= 0:
        return np.nan
    return fd_toa


def read_cwc_ro_fields(file_path: Path | str) -> dict[str, np.ndarray]:
    return {
        "lat": read_vdata_field(file_path, "Latitude").reshape(-1),
        "lon": read_vdata_field(file_path, "Longitude").reshape(-1),
        "ro_cwc_status": read_vdata_field(file_path, "RO_CWC_status").reshape(-1),
        "height_km": read_sd_dataset(file_path, "Height").astype(np.float32) / 1000.0,
        "ro_ice_effective_radius": read_sd_dataset(file_path, "RO_ice_effective_radius").astype(np.float32) / 10.0,
        "ro_liq_effective_radius": read_sd_dataset(file_path, "RO_liq_effective_radius").astype(np.float32) / 10.0,
    }


def parse_day_from_catalog_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def parse_day_from_any(value: str) -> date:
    if len(value) == 8 and value.isdigit():
        return datetime.strptime(value, "%Y%m%d").date()
    return datetime.strptime(value, "%Y-%m-%d").date()


def netcdf_time_slice(var: any) -> np.ndarray:
    data = var[0]
    if np.ma.isMaskedArray(data):
        arr = np.asarray(data.filled(np.nan))
    else:
        arr = np.asarray(data)
    fill_value = getattr(var, "_FillValue", None)
    if fill_value is not None and np.issubdtype(arr.dtype, np.floating):
        arr = arr.astype(np.float32, copy=False)
        arr[arr == fill_value] = np.nan
    return arr


def create_netcdf_with_coords(
    output_path: Path,
    day: date,
    title: str,
    summary: str,
) -> Dataset:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ds = Dataset(output_path, "w")
    ds.createDimension("time", 1)
    ds.createDimension("lat", GRID_LAT.size)
    ds.createDimension("lon", GRID_LON.size)
    time_var = ds.createVariable("time", "f8", ("time",))
    lat_var = ds.createVariable("lat", "f4", ("lat",))
    lon_var = ds.createVariable("lon", "f4", ("lon",))
    time_var.units = TIME_UNITS
    time_var.calendar = TIME_CALENDAR
    time_var[:] = [date2num(datetime(day.year, day.month, day.day), TIME_UNITS, calendar=TIME_CALENDAR)]
    lat_var[:] = GRID_LAT
    lon_var[:] = GRID_LON
    lat_var.units = "degrees_north"
    lon_var.units = "degrees_east"
    ds.title = title
    ds.summary = summary
    ds.history = f"Created on {datetime.utcnow().isoformat()}Z"
    return ds


def find_derived_netcdf(derived_root: Path, day: date) -> Path:
    year_dir = derived_root / f"{day.year:04d}"
    matches = sorted(year_dir.glob(f"MYD08_D3.A{day.strftime('%Y%j')}.*_derived.nc"))
    if not matches:
        raise FileNotFoundError(f"No derived NetCDF found for {day.isoformat()} under {year_dir}")
    return matches[0]


def find_modis_source_hdf(source_root: Path, day: date) -> Path:
    patterns = [
        source_root / f"MYD08_D3.A{day.strftime('%Y%j')}*.hdf",
        source_root / f"{day.year:04d}" / f"MYD08_D3.A{day.strftime('%Y%j')}*.hdf",
    ]
    matches: list[Path] = []
    for pattern in patterns:
        matches.extend(sorted(pattern.parent.glob(pattern.name)))
    if not matches:
        raise FileNotFoundError(f"No MYD08 source HDF found for {day.isoformat()} under {source_root}")
    return matches[0]


def read_modis_daily_source_fields(source_path: Path | str, variable_names: Iterable[str]) -> dict[str, np.ndarray]:
    fields: dict[str, np.ndarray] = {}
    for name in variable_names:
        fields[name] = roll_columns_to_180(read_sd_dataset_scaled(source_path, name))
    return fields


def valid_cloud_layer(layer_type: int, top_km: float, base_km: float) -> bool:
    return bool(layer_type > 0 and np.isfinite(top_km) and np.isfinite(base_km) and top_km >= base_km)


def classify_tic_lc_profile(
    layer_type_row: np.ndarray,
    layer_top_row: np.ndarray,
    layer_base_row: np.ndarray,
    phase_row: np.ndarray,
    fraction_row: np.ndarray,
    include_nimbostratus: bool = False,
) -> dict[str, object] | None:
    low_types = set(LOW_CLOUD_TYPES)
    if include_nimbostratus:
        low_types |= OPTIONAL_LOW_CLOUD_TYPES

    valid_layers = [
        idx
        for idx, layer_type in enumerate(layer_type_row)
        if valid_cloud_layer(int(layer_type), float(layer_top_row[idx]), float(layer_base_row[idx]))
    ]
    if not valid_layers:
        return None

    lc_candidates = [
        idx
        for idx in valid_layers
        if int(layer_type_row[idx]) in low_types
        and int(phase_row[idx]) == LOW_CLOUD_PHASE
        and float(layer_top_row[idx]) < 3.0
    ]
    if len(lc_candidates) != 1:
        return None
    lc_idx = lc_candidates[0]
    lc_top = float(layer_top_row[lc_idx])

    tic_candidates = [
        idx
        for idx in valid_layers
        if int(layer_type_row[idx]) == TIC_CLOUD_TYPE
        and int(phase_row[idx]) == ICE_PHASE
        and float(layer_top_row[idx]) >= 7.0
        and float(layer_base_row[idx]) > lc_top
    ]
    if not tic_candidates:
        return None
    if len(tic_candidates) != 1:
        return None
    tic_idx = tic_candidates[0]

    allowed = {lc_idx, *tic_candidates}
    disallowed_layers = [idx for idx in valid_layers if idx not in allowed]
    if disallowed_layers:
        return None

    return {
        "lc_idx": lc_idx,
        "tic_idx": tic_idx,
        "lc_top_km": float(layer_top_row[lc_idx]),
        "lc_base_km": float(layer_base_row[lc_idx]),
        "lc_phase": int(phase_row[lc_idx]),
        "lc_type": int(layer_type_row[lc_idx]),
        "lc_fraction": float(fraction_row[lc_idx]) if np.isfinite(float(fraction_row[lc_idx])) else np.nan,
        "tic_top_km": float(layer_top_row[tic_idx]),
        "tic_base_km": float(layer_base_row[tic_idx]),
        "tic_phase": int(phase_row[tic_idx]),
        "tic_type": int(layer_type_row[tic_idx]),
        "tic_fraction": float(fraction_row[tic_idx]) if np.isfinite(float(fraction_row[tic_idx])) else np.nan,
        "valid_layer_count": len(valid_layers),
        "tic_layer_count": len(tic_candidates),
    }


def find_columns(start_km: float, end_km: float, desc_array: np.ndarray) -> list[int]:
    asc_array = desc_array[::-1]
    n = len(asc_array)
    left_pos = int(np.searchsorted(asc_array, start_km, side="left"))
    right_pos = int(np.searchsorted(asc_array, end_km, side="right"))
    candidates = [n - 1 - i for i in range(left_pos, right_pos)]
    if candidates:
        return candidates

    best_idx: int | None = None
    best_dist = float("inf")
    for i in (left_pos - 1, right_pos):
        if 0 <= i < n:
            x = asc_array[i]
            if x < start_km:
                dist = start_km - x
            elif x > end_km:
                dist = x - end_km
            else:
                dist = 0.0
            if dist < best_dist:
                best_dist = dist
                best_idx = i
    return [n - 1 - best_idx] if best_idx is not None else []


def add_borders(indices: list[int], upper_bound: int) -> list[int]:
    if not indices:
        return indices
    out = [max(min(indices) - 1, 0), *indices, min(max(indices) + 1, upper_bound - 1)]
    return sorted(set(out))


def layer_indices_for_range(height_row_km: np.ndarray, base_km: float, top_km: float, upper_bound: int) -> list[int]:
    return add_borders(find_columns(base_km, top_km, height_row_km), upper_bound)


def cod_layer_stats(cod_row: np.ndarray, height_row_km: np.ndarray, base_km: float, top_km: float) -> dict[str, float | int]:
    cols = layer_indices_for_range(height_row_km, base_km, top_km, cod_row.size)
    if not cols:
        return {
            "value": np.nan,
            "bin_count": 0,
            "valid_bin_count": 0,
            "positive_bin_count": 0,
        }
    values = np.asarray(cod_row[cols], dtype=np.float32)
    valid = values[values >= 0]
    positive = valid[valid > 0]
    # FLXHR COD bins are stored in milli-optical-depth. Summing selected bins and
    # dividing by 1000 converts the layer total back to optical depth.
    value = float(valid.sum() / FLXHR_COD_SCALE) if valid.size else np.nan
    return {
        "value": value,
        "bin_count": len(cols),
        "valid_bin_count": int(valid.size),
        "positive_bin_count": int(positive.size),
    }


def sum_cod_for_layer(cod_row: np.ndarray, height_row_km: np.ndarray, base_km: float, top_km: float) -> float:
    return float(cod_layer_stats(cod_row, height_row_km, base_km, top_km)["value"])


def profile_layer_stats(
    profile_row: np.ndarray,
    height_row_km: np.ndarray,
    base_km: float,
    top_km: float,
    *,
    valid_min: float = 0.0,
) -> dict[str, float | int]:
    cols = layer_indices_for_range(height_row_km, base_km, top_km, profile_row.size)
    if not cols:
        return {
            "value": np.nan,
            "bin_count": 0,
            "valid_bin_count": 0,
        }
    values = np.asarray(profile_row[cols], dtype=np.float32)
    valid = values[np.isfinite(values) & (values > valid_min)]
    value = float(valid.mean()) if valid.size else np.nan
    return {
        "value": value,
        "bin_count": len(cols),
        "valid_bin_count": int(valid.size),
    }


def mean_profile_value_for_layer(
    profile_row: np.ndarray,
    height_row_km: np.ndarray,
    base_km: float,
    top_km: float,
    *,
    valid_min: float = 0.0,
) -> float:
    return float(
        profile_layer_stats(
            profile_row,
            height_row_km,
            base_km,
            top_km,
            valid_min=valid_min,
        )["value"]
    )


def nearest_layer_index_for_height(height_row_km: np.ndarray, target_km: float) -> int | None:
    heights = np.asarray(height_row_km, dtype=np.float32)
    valid = np.isfinite(heights)
    if not np.any(valid) or not np.isfinite(target_km):
        return None
    valid_indices = np.flatnonzero(valid)
    distances = np.abs(heights[valid] - float(target_km))
    return int(valid_indices[int(np.argmin(distances))])


def nearest_profile_value_at_height(
    profile_row: np.ndarray,
    height_row_km: np.ndarray,
    target_km: float,
) -> dict[str, float | int]:
    values = np.asarray(profile_row, dtype=np.float32)
    heights = np.asarray(height_row_km, dtype=np.float32)
    valid = np.isfinite(values) & np.isfinite(heights)
    if not np.any(valid) or not np.isfinite(target_km):
        return {
            "value": np.nan,
            "height_km": np.nan,
            "index": -1,
        }
    valid_indices = np.flatnonzero(valid)
    distances = np.abs(heights[valid] - float(target_km))
    best_idx = int(valid_indices[int(np.argmin(distances))])
    return {
        "value": float(values[best_idx]),
        "height_km": float(heights[best_idx]),
        "index": best_idx,
    }
