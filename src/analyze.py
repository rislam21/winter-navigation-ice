"""
First analysis: cut each ship's track into 1-hour segments, describe how it moved,
and cluster the segments into behaviour types (free sailing, convoy, waiting, slow in ice...).

Run on your laptop after pulling the data branch:
    python src/analyze.py --data path/to/data --k 4

Outputs:
    outputs/segments.csv       one row per ship-hour with features + cluster
    outputs/cluster_summary.csv  average features per cluster (to name the clusters)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

# Icebreakers in the Gulf of Bothnia (Finnish + Swedish). Matched by AIS name; edit if needed.
ICEBREAKERS = {
    "URHO", "SISU", "OTSO", "KONTIO", "POLARIS", "VOIMA", "FENNICA", "NORDICA",
    "ODEN", "ATLE", "FREJ", "YMER", "ALE",
}
EARTH_KM = 6371.0
FEATURES = ["mean_sog", "std_sog", "frac_stopped", "km_travelled", "straightness",
            "mean_turn", "min_icebreaker_km"]


def load(data: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read all Parquet files with DuckDB and return positions + latest ship metadata."""
    import duckdb

    con = duckdb.connect()
    positions = con.sql(f"""
        SELECT DISTINCT ON (mmsi, position_time) *
        FROM read_parquet('{(data / 'ais' / '*' / '*.parquet').as_posix()}',
                          hive_partitioning = true, union_by_name = true)
        WHERE navStat IS NULL OR navStat NOT IN (1, 5)   -- drop 'at anchor' and 'moored'
        ORDER BY mmsi, position_time
    """).df()
    vessels = con.sql(f"""
        SELECT * FROM read_parquet('{(data / 'vessels' / '*' / '*.parquet').as_posix()}',
                                   hive_partitioning = true, union_by_name = true)
        QUALIFY row_number() OVER (PARTITION BY mmsi ORDER BY collected_at DESC) = 1
    """).df()
    return positions, vessels


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_KM * np.arcsin(np.sqrt(a))


def nearest_icebreaker_km(pos: pd.DataFrame, icebreaker_mmsi: set[int]) -> pd.Series:
    """Distance from each position to the nearest icebreaker in the same snapshot."""
    out = pd.Series(np.nan, index=pos.index)
    for _, snap in pos.groupby("collected_at"):
        ib = snap[snap["mmsi"].isin(icebreaker_mmsi)]
        if ib.empty:
            continue
        d = haversine_km(snap["lat"].values[:, None], snap["lon"].values[:, None],
                         ib["lat"].values[None, :], ib["lon"].values[None, :])
        d[snap["mmsi"].values[:, None] == ib["mmsi"].values[None, :]] = np.nan  # not itself
        with np.errstate(all="ignore"):
            out.loc[snap.index] = np.nanmin(np.where(np.isnan(d), np.inf, d), axis=1)
    return out.replace(np.inf, np.nan)


def build_segments(pos: pd.DataFrame, icebreaker_mmsi: set[int] = frozenset()) -> pd.DataFrame:
    """One row per ship per hour, with movement features."""
    pos = pos.dropna(subset=["position_time"]).sort_values(["mmsi", "position_time"]).copy()
    pos["ib_km"] = nearest_icebreaker_km(pos, set(icebreaker_mmsi))
    pos["hour"] = pos["position_time"].dt.floor("h")

    g = pos.groupby("mmsi")
    pos["step_km"] = haversine_km(g["lat"].shift(), g["lon"].shift(), pos["lat"], pos["lon"])
    pos.loc[pos["hour"] != g["hour"].shift(), "step_km"] = np.nan   # no steps across segments
    turn = (pos["cog"] - g["cog"].shift()).abs()
    pos["turn"] = np.minimum(turn, 360 - turn)

    rows = []
    for (mmsi, hour), s in pos.groupby(["mmsi", "hour"]):
        if len(s) < 3:
            continue
        path = s["step_km"].sum()
        net = haversine_km(s["lat"].iloc[0], s["lon"].iloc[0], s["lat"].iloc[-1], s["lon"].iloc[-1])
        rows.append({
            "mmsi": mmsi, "hour": hour, "n_points": len(s),
            "lat": s["lat"].mean(), "lon": s["lon"].mean(),
            "mean_sog": s["sog"].mean(), "std_sog": s["sog"].std(),
            "frac_stopped": (s["sog"] < 1.0).mean(),
            "km_travelled": path,
            "straightness": net / path if path > 0.05 else 0.0,
            "mean_turn": s["turn"].mean(),
            "min_icebreaker_km": s["ib_km"].min(),
        })
    return pd.DataFrame(rows)


def cluster(seg: pd.DataFrame, k: int) -> pd.DataFrame:
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    X = seg[FEATURES].copy()
    X["min_icebreaker_km"] = X["min_icebreaker_km"].fillna(200).clip(upper=200)  # none nearby
    X = X.fillna(X.median())
    seg = seg.copy()
    seg["cluster"] = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(
        StandardScaler().fit_transform(X))
    return seg


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--k", type=int, default=4, help="number of behaviour clusters")
    ap.add_argument("--out", default="outputs")
    args = ap.parse_args()

    positions, vessels = load(Path(args.data))
    names = vessels.set_index("mmsi")["name"].str.upper().str.strip() if "name" in vessels else pd.Series(dtype=str)
    icebreakers = set(names[names.isin(ICEBREAKERS)].index)
    print(f"{len(positions):,} positions, {positions['mmsi'].nunique()} ships, "
          f"icebreakers found: {sorted(names[names.isin(ICEBREAKERS)].unique())}")

    seg = build_segments(positions, icebreakers)
    seg = seg[~seg["mmsi"].isin(icebreakers)]           # study merchant ships, not icebreakers
    seg = cluster(seg, args.k)
    seg = seg.merge(vessels, on="mmsi", how="left", suffixes=("", "_meta"))

    out = Path(args.out)
    out.mkdir(exist_ok=True)
    seg.to_csv(out / "segments.csv", index=False)
    summary = seg.groupby("cluster")[FEATURES].mean().round(2)
    summary["segments"] = seg["cluster"].value_counts().sort_index()
    summary.to_csv(out / "cluster_summary.csv")
    print("\nAverage behaviour per cluster (name them from these numbers):")
    print(summary.to_string())


if __name__ == "__main__":
    main()
