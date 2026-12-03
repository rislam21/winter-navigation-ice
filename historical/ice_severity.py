"""
Turn the downloaded ice files into one row per winter: how severe was it?

Usage:
    python historical/ice_severity.py
Output:
    historical/outputs/winter_severity.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from common import cell_area_km2

CONC_NAMES = ("sea_ice_area_fraction", "siconc", "ice_concentration", "SIC", "conc")
THICK_NAMES = ("sea_ice_thickness", "sithick", "ice_thickness", "SIT", "thick")


def severity_from_arrays(times, lat, lon, conc=None, thick=None, min_extent_km2=1000.0) -> dict:
    """
    times: (t,) datetimes; lat (y,), lon (x,); conc/thick: (t, y, x) arrays, NaN on land.
    conc may be a fraction (0-1) or percent (0-100). At least one of conc/thick is required.
    """
    area = cell_area_km2(np.asarray(lat, float), np.asarray(lon, float))
    if conc is not None:
        conc = np.asarray(conc, float)
        if np.nanmax(conc) > 1.5:          # percent -> fraction
            conc = conc / 100.0
        ice = np.nan_to_num(conc) >= 0.15
        cover = np.where(ice, np.nan_to_num(conc), 0.0)
    else:
        ice = np.nan_to_num(np.asarray(thick, float)) > 0
        cover = ice.astype(float)

    extent = (ice * area).sum(axis=(1, 2))                       # km2 per day
    out = {
        "max_extent_km2": float(extent.max()),
        "date_of_max": pd.Timestamp(times[int(extent.argmax())]).date().isoformat(),
        "ice_days": int((extent >= min_extent_km2).sum()),
        "mean_extent_km2": float(extent.mean()),
    }
    if thick is not None:
        th = np.nan_to_num(np.asarray(thick, float))
        if th.max() > 20:                                         # stored in cm -> m
            th = th / 100.0
        vol = (th * cover * area).sum(axis=(1, 2)) / 1000.0     # km3 per day
        peak = int(extent.argmax())
        on_ice = ice[peak]
        out["max_volume_km3"] = float(vol.max())
        out["volume_days_km3"] = float(vol.sum())               # severity over the whole winter
        out["peak_mean_thickness_cm"] = float(th[peak][on_ice].mean() * 100) if on_ice.any() else 0.0
    return out


def _find(ds, names):
    for v in ds.data_vars:
        if ds[v].attrs.get("standard_name") in names or v in names:
            return ds[v]
    return None


def severity_from_file(path: Path) -> dict:
    import xarray as xr

    with xr.open_dataset(path) as ds:
        lat = ds["latitude" if "latitude" in ds.coords else "lat"].values
        lon = ds["longitude" if "longitude" in ds.coords else "lon"].values
        conc, thick = _find(ds, CONC_NAMES), _find(ds, THICK_NAMES)
        if conc is None and thick is None:
            raise ValueError(f"no ice variable found; variables are {list(ds.data_vars)}")
        row = severity_from_arrays(
            ds["time"].values, lat, lon,
            None if conc is None else conc.squeeze().values,
            None if thick is None else thick.squeeze().values,
        )
    row["winter"] = path.stem.replace("ice_", "")
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ice", default="historical/data/ice")
    ap.add_argument("--out", default="historical/outputs/winter_severity.csv")
    args = ap.parse_args()

    rows = []
    for f in sorted(Path(args.ice).glob("ice_*.nc")):
        try:
            rows.append(severity_from_file(f))
            print(f"{f.name}: max extent {rows[-1]['max_extent_km2']:,.0f} km2")
        except Exception as exc:
            print(f"{f.name}: skipped ({exc})")
    df = pd.DataFrame(rows).set_index("winter").sort_index()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out)
    print(f"\nSaved {len(df)} winters to {args.out}")


if __name__ == "__main__":
    main()
