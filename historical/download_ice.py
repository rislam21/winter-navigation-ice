"""
Download daily Baltic ice charts for past winters (Gulf of Bothnia only), one file per winter.

Source: Copernicus Marine product SEAICE_BAL_PHY_L4_MY_011_019 (FMI ice service reanalysis,
daily, ~1 km, winters since 1980). Free account needed once:
    pip install copernicusmarine
    copernicusmarine login

Usage:
    python historical/download_ice.py --first 2006 --last 2025
    (2006 = winter 2006-07, 2025 = winter 2025-26)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import copernicusmarine

from common import BBOX

PRODUCT = "SEAICE_BAL_PHY_L4_MY_011_019"


def find_dataset_id() -> str:
    """Look up the daily dataset id inside the product (ids change between versions)."""
    cat = copernicusmarine.describe(product_id=PRODUCT)
    ids = [d.dataset_id for p in cat.products for d in p.datasets]
    print("Datasets in product:", ids)
    daily = [i for i in ids if "P1D" in i] or ids
    return daily[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", type=int, default=2006, help="first winter start year")
    ap.add_argument("--last", type=int, default=2025, help="last winter start year")
    ap.add_argument("--dataset", help="dataset id (found automatically if left out)")
    ap.add_argument("--out", default="historical/data/ice")
    args = ap.parse_args()

    dataset = args.dataset or find_dataset_id()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    for year in range(args.first, args.last + 1):
        name = f"ice_{year}-{(year + 1) % 100:02d}.nc"
        if (out / name).exists():
            print(f"{name} already downloaded")
            continue
        print(f"Downloading winter {year}-{year + 1} ...")
        try:
            copernicusmarine.subset(
                dataset_id=dataset,
                minimum_longitude=BBOX["lon_min"], maximum_longitude=BBOX["lon_max"],
                minimum_latitude=BBOX["lat_min"], maximum_latitude=BBOX["lat_max"],
                start_datetime=f"{year}-11-01T00:00:00",
                end_datetime=f"{year + 1}-06-15T00:00:00",
                output_directory=str(out),
                output_filename=name,
            )
        except Exception as exc:  # e.g. a winter outside the dataset's time range
            print(f"  skipped: {exc}")


if __name__ == "__main__":
    main()
