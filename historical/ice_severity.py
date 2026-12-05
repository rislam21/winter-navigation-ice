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
MIN_ICE_DAYS = 60          # the Bothnian Bay freezes every winter for months; fewer days = broken file
MIN_DATA_DAYS = 100        # normal winters have ~140-180 chart days; fewer = incomplete file
MAX_THICKNESS_M = 3.0   # charted Baltic ice thickness is far below this; larger values are errors
THICK_NAMES = ("sea_ice_thickness", "sithick", "ice_thickness", "SIT", "thick")


def severity_from_arrays(times, lat, lon, conc=None, thick=None, min_extent_km2=1000.0) -> dict:
    """
    times: (t,) datetimes; lat (y,), lon (x,); conc/thick: (t, y, x) arrays, NaN on land.
    conc may be a fraction (0-1) or percent (0-100). At least one of conc/thick is required.
    """
    area = cell_area_km2(np.asarray(lat, float), np.asarray(lon, float))
    notes = []
    if conc is not None:
        conc = np.asarray(conc, float)
        conc = np.where(conc < 0, np.nan, conc)                    # fill values
        if np.nanmax(conc) > 1.5:                                  # whole file in percent
            conc = conc / 100.0
        conc = np.clip(conc, 0, 1)
        has_data = np.isfinite(conc).any(axis=(1, 2))
        ice = np.nan_to_num(conc) >= 0.15
        cover = np.where(ice, np.nan_to_num(conc), 0.0)
    else:
        th0 = np.asarray(thick, float)
        has_data = np.isfinite(th0).any(axis=(1, 2))
        ice = np.nan_to_num(th0) > 0
        cover = ice.astype(float)
    # FMI publishes no chart on ice-free days (November, late spring), so missing days are normal.
    # A winter is only incomplete when it has far fewer chart days than a normal season (~140-180).
    missing_days = int((~has_data).sum())
    data_days = int(has_data.sum())
    if data_days < MIN_DATA_DAYS:
        notes.append(f"DATA GAP: only {data_days} of {len(has_data)} days have ice charts")

    extent = (ice * area).sum(axis=(1, 2))                       # km2 per day
    out = {
        "max_extent_km2": float(extent.max()),
        "date_of_max": pd.Timestamp(times[int(extent.argmax())]).date().isoformat(),
        "ice_days": int((extent >= min_extent_km2).sum()),
        "mean_extent_km2": float(extent.mean()),
    }
    if thick is not None:
        th = np.asarray(thick, float)
        th = np.where(th < 0, np.nan, th)                          # fill values
        if np.nanmax(th) > 5:                                      # whole file in cm (> 5 m is impossible)
            th = th / 100.0
        too_thick = th > MAX_THICKNESS_M
        if np.nansum(too_thick):
            notes.append(f"{int(np.nansum(too_thick))} cells thicker than {MAX_THICKNESS_M} m ignored")
        th = np.nan_to_num(np.where(too_thick, np.nan, th))
        vol = (th * cover * area).sum(axis=(1, 2)) / 1000.0     # km3 per day
        peak = int(extent.argmax())
        on_ice = ice[peak]
        out["max_volume_km3"] = float(vol.max())
        out["volume_days_km3"] = float(vol.sum())               # severity over the whole winter
        out["peak_mean_thickness_cm"] = float(th[peak][on_ice].mean() * 100) if on_ice.any() else 0.0
    if out["ice_days"] < MIN_ICE_DAYS:
        notes.append(f"DATA GAP: only {out['ice_days']} ice days; the Bothnian Bay freezes every winter, "
                     "so the file is probably incomplete")
    out["missing_days"] = missing_days
    out["chart_days"] = data_days
    out["data_ok"] = not any(n.startswith("DATA GAP") for n in notes) and out["ice_days"] > 0
    out["notes"] = "; ".join(notes)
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
            r = rows[-1]
            print(f"{f.name}: max extent {r['max_extent_km2']:,.0f} km2, ice days {r['ice_days']}"
                  + (f", peak thickness {r['peak_mean_thickness_cm']:.0f} cm" if 'peak_mean_thickness_cm' in r else "")
                  + (f"  [check: {r['notes']}]" if r.get('notes') else ""))
        except Exception as exc:
            print(f"{f.name}: skipped ({exc})")
    df = pd.DataFrame(rows).set_index("winter").sort_index()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out)
    print(f"\nSaved {len(df)} winters to {args.out}")


if __name__ == "__main__":
    main()
