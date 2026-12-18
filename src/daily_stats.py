"""
Daily summary of the collected data, for the website's "this winter, day by day" chart.

Reads every AIS Parquet file on the data branch and writes one small JSON:
    python src/daily_stats.py --data databranch/data --out live/stats.json

Per day (UTC): snapshots, average ships and moving ships per snapshot, and the average speed of
moving cargo + tanker ships in the Bothnian Bay (north of 63.5°N) and the Bothnian Sea.
When the ice arrives, the Bothnian Bay speed should drop first.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

BAY_LAT = 63.5


def daily_stats(data: Path) -> list[dict]:
    import duckdb

    ais = (data / "ais" / "*" / "*.parquet").as_posix()
    vessels_glob = list((data / "vessels").glob("*/*.parquet"))
    con = duckdb.connect()
    if vessels_glob:
        v = (data / "vessels" / "*" / "*.parquet").as_posix()
        meta = f"""SELECT mmsi, max(TRY_CAST(shipType AS INTEGER)) AS ship_type
                   FROM read_parquet('{v}', union_by_name = true) GROUP BY mmsi"""
    else:
        meta = "SELECT NULL::BIGINT AS mmsi, NULL::INTEGER AS ship_type WHERE false"
    rows = con.sql(f"""
        WITH meta AS ({meta}),
        p AS (
            SELECT CAST(p.date AS VARCHAR) AS day, p.collected_at, p.mmsi, p.lat, p.sog,
                   coalesce(m.ship_type BETWEEN 70 AND 89, false) AS big
            FROM read_parquet('{ais}', hive_partitioning = true, union_by_name = true) p
            LEFT JOIN meta m USING (mmsi)
        ),
        snap AS (
            SELECT day, collected_at, count(*) AS ships, count(*) FILTER (WHERE sog >= 1) AS moving
            FROM p GROUP BY day, collected_at
        ),
        per_day AS (
            SELECT day, count(*) AS snapshots, round(avg(ships), 1) AS ships, round(avg(moving), 1) AS moving
            FROM snap GROUP BY day
        ),
        speed AS (
            SELECT day,
                   round(avg(sog) FILTER (WHERE big AND sog >= 1 AND lat >= {BAY_LAT}), 2) AS bay_speed,
                   round(avg(sog) FILTER (WHERE big AND sog >= 1 AND lat <  {BAY_LAT}), 2) AS sea_speed,
                   round(avg(CASE WHEN sog < 1 THEN 1.0 ELSE 0.0 END) FILTER (WHERE big AND lat >= {BAY_LAT}), 3)
                       AS bay_stopped_share
            FROM p GROUP BY day
        )
        SELECT * FROM per_day JOIN speed USING (day) ORDER BY day
    """).fetchall()
    cols = ["day", "snapshots", "ships", "moving", "bay_speed", "sea_speed", "bay_stopped_share"]
    return [dict(zip(cols, r)) for r in rows]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="live/stats.json")
    args = ap.parse_args()
    days = daily_stats(Path(args.data))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "updated": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "note": "Per UTC day. Speeds: moving (>= 1 kn) cargo + tanker ships. Bay = north of 63.5N.",
        "days": days,
    }, separators=(",", ":")))
    print(f"Daily stats: {len(days)} days written to {out}")


if __name__ == "__main__":
    main()
