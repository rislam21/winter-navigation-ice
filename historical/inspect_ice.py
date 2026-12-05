"""
Show what is inside one ice file, to find unit or data problems.
    python historical/inspect_ice.py historical/data/ice/ice_2015-16.nc
"""
import sys

import numpy as np
import xarray as xr

path = sys.argv[1] if len(sys.argv) > 1 else "historical/data/ice/ice_2015-16.nc"
with xr.open_dataset(path) as ds:
    print(ds)
    print("\nPer variable: units, min, max, and first/last day")
    for v in ds.data_vars:
        a = ds[v]
        vals = a.values.astype(float)
        print(f"- {v}: standard_name={a.attrs.get('standard_name')} units={a.attrs.get('units')} "
              f"min={np.nanmin(vals):.3f} max={np.nanmax(vals):.3f} shape={a.shape}")
    t = ds["time"].values
    print(f"\nTime: {len(t)} days from {str(t[0])[:10]} to {str(t[-1])[:10]}")
    print("\nDaily max per variable (every 10th day):")
    for i in range(0, len(t), 10):
        row = [f"{str(t[i])[:10]}"]
        for v in ds.data_vars:
            day = ds[v].isel(time=i).values.astype(float)
            row.append(f"{v}={np.nanmax(day) if np.isfinite(day).any() else float('nan'):.2f}")
        print("  " + "  ".join(row))
