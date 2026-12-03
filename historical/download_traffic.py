"""
Download historical ship-traffic maps (1 km grids, GeoTIFF, EPSG:3035):

  emodnet  EMODnet vessel density, MONTHLY, 2017-2024, hours per km2 per month.
           Downloaded for cargo (09) and tanker (10) ships. Large files (several GB).
  helcom   HELCOM shipping traffic intensity, YEARLY, 2006-2024 (no 2017-2018),
           number of ship crossings per cell. Smaller files.

Usage:
    python historical/download_traffic.py helcom
    python historical/download_traffic.py emodnet          # cargo + tanker
    python historical/download_traffic.py emodnet --types 09
"""
from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

import requests

EMODNET = ("https://ows.emodnet-humanactivities.eu/geonetwork/srv/api/records/"
           "0f2f3ff1-30ef-49e1-96e7-8ca78d58a07c/attachments/EMODnet_HA_Vessel_Density_{t}.zip")
HELCOM = "https://maps.helcom.fi/website/download/Shipping_traffic_intensity/{y}.zip"
HELCOM_YEARS = [y for y in range(2006, 2025) if y not in (2017, 2018)]


def download(url: str, target: Path) -> Path | None:
    """Stream a file to disk, resuming if a partial download exists."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")
    if target.exists():
        print(f"  {target.name}: already downloaded")
        return target
    done = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={done}-"} if done else {}
    with requests.get(url, headers=headers, stream=True, timeout=120) as r:
        if r.status_code == 404:
            print(f"  {url}: not found, skipped")
            return None
        r.raise_for_status()
        mode = "ab" if r.status_code == 206 else "wb"
        total = int(r.headers.get("Content-Length", 0)) + (done if mode == "ab" else 0)
        with open(part, mode) as fh:
            for i, chunk in enumerate(r.iter_content(chunk_size=1 << 20)):
                fh.write(chunk)
                if i % 200 == 0 and total:
                    print(f"  {target.name}: {fh.tell() / total:.0%}", end="\r")
    part.rename(target)
    print(f"  {target.name}: done            ")
    return target


def unzip(path: Path, dest: Path) -> None:
    with zipfile.ZipFile(path) as z:
        members = [m for m in z.namelist() if m.lower().endswith((".tif", ".tiff"))]
        for m in members:
            if not (dest / Path(m).name).exists():
                with z.open(m) as src, open(dest / Path(m).name, "wb") as dst:
                    dst.write(src.read())
    print(f"  unpacked {len(members)} GeoTIFFs into {dest}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", choices=["emodnet", "helcom"])
    ap.add_argument("--types", nargs="+", default=["09", "10"],
                    help="EMODnet ship types: 09 cargo, 10 tanker, all = every type")
    ap.add_argument("--out", default="historical/data/traffic")
    args = ap.parse_args()
    root = Path(args.out) / args.source

    if args.source == "helcom":
        for y in HELCOM_YEARS:
            z = download(HELCOM.format(y=y), root / "zips" / f"{y}.zip")
            if z:
                (root / "all").mkdir(parents=True, exist_ok=True)
                unzip(z, root / "all")
    else:
        for t in args.types:
            z = download(EMODNET.format(t=t), root / "zips" / f"{t}.zip")
            if z:
                (root / t).mkdir(parents=True, exist_ok=True)
                unzip(z, root / t)
    print("Tip: delete the zips folder afterwards to save space.")


if __name__ == "__main__":
    main()
