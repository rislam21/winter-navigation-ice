"""
Download Baltic Sea ice thickness (FMI ice service, via Copernicus Marine) for the Gulf of Bothnia.

Ice charts are archived, so this does NOT need to run all winter: run it on your laptop
once a month, or once at the end of the season.

One-time setup (free account at https://marine.copernicus.eu):
    pip install copernicusmarine
    copernicusmarine login

Usage:
    python src/get_ice.py --start 2026-12-01 --end 2026-12-31

Check the dataset id in the Copernicus catalogue (product SEAICE_BAL_SEAICE_L4_NRT_OBSERVATIONS_011_011)
if the download says it does not exist; ids sometimes change between versions.
"""
import argparse

import copernicusmarine

DEFAULT_DATASET = "cmems_obs-si_bal_phy-sit_nrt_l4_P1D-m"   # sea ice thickness, daily


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", required=True, help="YYYY-MM-DD")
    ap.add_argument("--end", required=True, help="YYYY-MM-DD")
    ap.add_argument("--dataset", default=DEFAULT_DATASET)
    ap.add_argument("--out", default="data/ice")
    args = ap.parse_args()

    copernicusmarine.subset(
        dataset_id=args.dataset,
        minimum_longitude=17.0, maximum_longitude=25.8,
        minimum_latitude=60.3, maximum_latitude=66.0,
        start_datetime=f"{args.start}T00:00:00",
        end_datetime=f"{args.end}T23:59:59",
        output_directory=args.out,
        output_filename=f"ice_{args.start}_{args.end}.nc",
    )
    print(f"Saved to {args.out}")


if __name__ == "__main__":
    main()
