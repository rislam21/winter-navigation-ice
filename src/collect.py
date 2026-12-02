"""
Collect winter-navigation data for the Gulf of Bothnia from Fintraffic Digitraffic.

Every run (GitHub Actions, every 10 minutes):
  - AIS ship positions inside the Gulf of Bothnia -> data/ais/date=YYYY-MM-DD/HHMMSS.parquet

Once per hour (first run of each hour):
  - AIS vessel metadata (name, type, size) for ships seen -> data/vessels/date=.../HH.parquet
  - Winter navigation v2 (icebreaker vessels, dirways) raw JSON -> data/winternav/date=.../HH_*.json.gz

Data source: Fintraffic / digitraffic.fi, license CC 4.0 BY
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

BASE = "https://meri.digitraffic.fi/api"
HEADERS = {
    # Digitraffic asks API users to identify themselves
    "Digitraffic-User": "rislam21/winter-navigation-ice",
    "Accept-Encoding": "gzip",
}

# Gulf of Bothnia: Bothnian Sea + the Quark + Bothnian Bay
BBOX = {"lat_min": 60.3, "lat_max": 66.0, "lon_min": 17.0, "lon_max": 25.8}

POSITION_COLUMNS = [
    "mmsi", "lat", "lon", "sog", "cog", "heading", "navStat", "rot",
    "posAcc", "raim", "position_time", "collected_at",
]
NUMERIC = ["mmsi", "lat", "lon", "sog", "cog", "heading", "navStat", "rot"]


def get_json(path: str, params: dict | None = None, retries: int = 3):
    """GET a Digitraffic endpoint with simple retries."""
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(f"{BASE}{path}", headers=HEADERS, params=params, timeout=60)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as exc:
            print(f"  {path} attempt {attempt} failed: {exc}", file=sys.stderr)
            if attempt == retries:
                raise
            time.sleep(5 * attempt)


def _position_time(df: pd.DataFrame) -> pd.Series:
    """Epoch time of the position report, whichever field the API provides."""
    if "timestampExternal" in df:          # REST API: epoch milliseconds
        return pd.to_datetime(pd.to_numeric(df["timestampExternal"], errors="coerce"), unit="ms", utc=True)
    if "time" in df:                       # MQTT-style: epoch seconds
        return pd.to_datetime(pd.to_numeric(df["time"], errors="coerce"), unit="s", utc=True)
    return pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns, UTC]")


def parse_locations(geojson: dict, collected_at: datetime) -> pd.DataFrame:
    """Turn the AIS locations GeoJSON into a tidy table, Gulf of Bothnia only."""
    rows = []
    for feat in geojson.get("features", []):
        props = dict(feat.get("properties") or {})
        coords = (feat.get("geometry") or {}).get("coordinates") or [None, None]
        props.setdefault("mmsi", feat.get("mmsi"))
        props["lon"], props["lat"] = coords[0], coords[1]
        rows.append(props)

    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=POSITION_COLUMNS)

    for col in NUMERIC:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    inside = df["lat"].between(BBOX["lat_min"], BBOX["lat_max"]) & df["lon"].between(
        BBOX["lon_min"], BBOX["lon_max"]
    )
    df = df[inside].copy()
    df["position_time"] = _position_time(df)
    df["collected_at"] = pd.Timestamp(collected_at)

    for col in POSITION_COLUMNS:
        if col not in df:
            df[col] = pd.NA
    df = df[POSITION_COLUMNS].dropna(subset=["mmsi", "lat", "lon"])
    df["mmsi"] = df["mmsi"].astype("int64")
    for col in ("posAcc", "raim"):
        df[col] = df[col].astype("boolean")
    return df.reset_index(drop=True)


def parse_vessels(vessels: list, mmsis: set[int], collected_at: datetime) -> pd.DataFrame:
    """Keep metadata only for ships seen in the Gulf of Bothnia."""
    df = pd.DataFrame(vessels)
    if df.empty or "mmsi" not in df:
        return df
    df["mmsi"] = pd.to_numeric(df["mmsi"], errors="coerce")
    df = df[df["mmsi"].isin(mmsis)].copy()
    df["collected_at"] = pd.Timestamp(collected_at)
    # Store everything as text except mmsi so daily files always share one schema
    for col in df.columns:
        if col not in ("mmsi", "collected_at"):
            df[col] = df[col].astype("string")
    df["mmsi"] = df["mmsi"].astype("int64")
    return df.reset_index(drop=True)


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    """Write a DataFrame to Parquet with DuckDB (zstd compressed)."""
    import duckdb

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    con = duckdb.connect()
    con.register("frame", df)
    con.execute(f"COPY frame TO '{tmp.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    con.close()
    os.replace(tmp, path)


def write_json_gz(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data", help="output folder")
    args = ap.parse_args()

    out = Path(args.out)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    day = f"date={now:%Y-%m-%d}"
    failures = 0

    # 1) Ship positions, every run
    try:
        positions = parse_locations(get_json("/ais/v1/locations"), now)
        write_parquet(positions, out / "ais" / day / f"{now:%H%M%S}.parquet")
        print(f"AIS: {len(positions)} positions saved")
    except Exception as exc:  # keep going; one bad run must not stop the season
        print(f"AIS failed: {exc}", file=sys.stderr)
        positions, failures = pd.DataFrame(columns=POSITION_COLUMNS), failures + 1

    # 2) Hourly extras (only if this hour is not saved yet)
    hour = f"{now:%H}"
    vessels_file = out / "vessels" / day / f"{hour}.parquet"
    if not vessels_file.exists() and len(positions):
        try:
            meta = parse_vessels(get_json("/ais/v1/vessels"), set(positions["mmsi"]), now)
            write_parquet(meta, vessels_file)
            print(f"Vessels: {len(meta)} metadata rows saved")
        except Exception as exc:
            print(f"Vessel metadata failed: {exc}", file=sys.stderr)
            failures += 1

    for name in ("vessels", "dirways"):
        target = out / "winternav" / day / f"{hour}_{name}.json.gz"
        if target.exists():
            continue
        try:
            write_json_gz(
                {"collected_at": now.isoformat(), "data": get_json(f"/winter-navigation/v2/{name}")},
                target,
            )
            print(f"Winter navigation {name}: saved")
        except Exception as exc:
            print(f"Winter navigation {name} failed: {exc}", file=sys.stderr)
            failures += 1

    # Fail the run only if everything failed, so GitHub emails you
    return 1 if failures and not len(positions) else 0


if __name__ == "__main__":
    sys.exit(main())
