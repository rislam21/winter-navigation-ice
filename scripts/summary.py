"""
Quick overview of the collected data with DuckDB.
Run after "2. Get latest data from GitHub":
    python scripts/summary.py
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
AIS = (ROOT / "data-branch" / "data" / "ais" / "*" / "*.parquet").as_posix()
VESSELS = (ROOT / "data-branch" / "data" / "vessels" / "*" / "*.parquet").as_posix()

if not list((ROOT / "data-branch" / "data" / "ais").glob("*/*.parquet")):
    raise SystemExit("No data yet. Run the task '2. Get latest data from GitHub' first.")

con = duckdb.connect()
con.sql(f"CREATE VIEW positions AS SELECT * FROM read_parquet('{AIS}', hive_partitioning = true, union_by_name = true)")

print("\n=== Data per day ===")
con.sql("""
    SELECT date,
           count(DISTINCT collected_at) AS snapshots,
           count(*)                     AS positions,
           count(DISTINCT mmsi)         AS ships
    FROM positions GROUP BY date ORDER BY date
""").show()

print("=== Average speed of moving ships per day (knots) ===")
con.sql("""
    SELECT date,
           round(avg(sog) FILTER (WHERE lat >= 63.5 AND sog >= 1), 1) AS bothnian_bay,
           round(avg(sog) FILTER (WHERE lat <  63.5 AND sog >= 1), 1) AS bothnian_sea,
           count(*) FILTER (WHERE sog < 1)                            AS stopped_reports
    FROM positions
    GROUP BY date ORDER BY date
""").show()

if list((ROOT / "data-branch" / "data" / "vessels").glob("*/*.parquet")):
    print("=== Most seen ships ===")
    con.sql(f"""
        WITH names AS (
            SELECT mmsi, any_value(name) AS name
            FROM read_parquet('{VESSELS}', hive_partitioning = true, union_by_name = true)
            GROUP BY mmsi)
        SELECT p.mmsi, n.name, count(*) AS reports, round(avg(p.sog), 1) AS avg_speed
        FROM positions p LEFT JOIN names n USING (mmsi)
        GROUP BY p.mmsi, n.name ORDER BY reports DESC LIMIT 10
    """).show()
