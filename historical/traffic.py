"""
Sum ship traffic inside the Gulf of Bothnia for every downloaded GeoTIFF.

  EMODnet (monthly): value = vessel-hours in the Gulf of Bothnia that month
  HELCOM  (yearly):  value = ship cell-crossings in the Gulf of Bothnia that year

Usage:
    python historical/traffic.py
Output:
    historical/outputs/traffic.csv   (source, ship_type, year, month, value, file)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from common import BBOX, parse_period


def window_sum(values: np.ndarray, nodata=None) -> float:
    """Sum of valid cells (ignores nodata, NaN and negative fill values)."""
    v = np.asarray(values, float)
    bad = ~np.isfinite(v) | (v < 0)
    if nodata is not None:
        bad |= v == nodata
    return float(np.where(bad, 0.0, v).sum())


def gulf_sum(path: Path) -> float:
    """Read only the Gulf of Bothnia part of a (Europe-wide) raster and sum it."""
    import rasterio
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    with rasterio.open(path) as src:
        bounds = transform_bounds("EPSG:4326", src.crs, BBOX["lon_min"], BBOX["lat_min"],
                                  BBOX["lon_max"], BBOX["lat_max"])
        win = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
        return window_sum(src.read(1, window=win, boundless=True, fill_value=0), src.nodata)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", default="historical/data/traffic")
    ap.add_argument("--out", default="historical/outputs/traffic.csv")
    args = ap.parse_args()

    rows, unparsed = [], []
    for tif in sorted(Path(args.traffic).glob("*/*/*.tif*")):
        source, ship_type = tif.parts[-3], tif.parts[-2]
        year, month = parse_period(tif.name)
        if year is None:
            unparsed.append(tif.name)
            continue
        rows.append({"source": source, "ship_type": ship_type, "year": year, "month": month,
                     "value": gulf_sum(tif), "file": tif.name})
        print(f"{tif.name}: {rows[-1]['value']:,.0f}")

    if unparsed:
        print("\nCould not read a year from these names (rename them or edit parse_period):")
        print("\n".join(unparsed[:20]))
    df = pd.DataFrame(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    print(f"\nSaved {len(df)} rows to {args.out}")


if __name__ == "__main__":
    main()
