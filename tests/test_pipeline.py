"""Offline tests with fake Digitraffic responses (no network, no DuckDB needed)."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from collect import parse_locations, parse_vessels  # noqa: E402
from analyze import build_segments, cluster  # noqa: E402

NOW = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)


def feature(mmsi, lon, lat, sog, cog=10, nav=0, ts=NOW):
    return {"mmsi": mmsi, "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {"mmsi": mmsi, "sog": sog, "cog": cog, "navStat": nav, "rot": 0,
                           "posAcc": True, "raim": False, "heading": cog, "timestamp": 30,
                           "timestampExternal": int(ts.timestamp() * 1000)}}


def test_parse_locations_keeps_only_gulf_of_bothnia():
    geo = {"type": "FeatureCollection", "features": [
        feature(1, 22.0, 64.5, 10.0),     # Bothnian Bay -> kept
        feature(2, 24.9, 60.1, 12.0),     # Helsinki, Gulf of Finland -> dropped
        feature(3, 10.0, 55.0, 8.0),      # Denmark -> dropped
    ]}
    df = parse_locations(geo, NOW)
    assert set(df["mmsi"]) == {1}
    assert df["position_time"].iloc[0] == pd.Timestamp(NOW)
    assert {"lat", "lon", "sog", "collected_at"} <= set(df.columns)


def test_parse_vessels_filters_to_seen_ships():
    df = parse_vessels([{"mmsi": 1, "name": "OTSO", "shipType": 52},
                        {"mmsi": 9, "name": "OTHER", "shipType": 70}], {1}, NOW)
    assert list(df["mmsi"]) == [1] and df["name"].iloc[0] == "OTSO"


def fake_positions():
    rows = []
    for i in range(6):                       # 6 snapshots, 10 minutes apart
        t = NOW + timedelta(minutes=10 * i)
        rows.append(feature(100, 22.0 + 0.03 * i, 64.5, 12.0, ts=t))   # free sailing
        rows.append(feature(200, 23.0, 65.0, 0.2, ts=t))                # stuck / waiting
        rows.append(feature(300, 23.5 + 0.01 * i, 65.2, 4.0, ts=t))     # slow in convoy
        rows.append(feature(999, 23.5 + 0.01 * i, 65.21, 4.5, ts=t))    # icebreaker ahead
    frames = [parse_locations({"features": [r]}, NOW + timedelta(minutes=10 * (k // 4)))
              for k, r in enumerate(rows)]
    return pd.concat(frames, ignore_index=True)


def test_segments_and_clusters():
    seg = build_segments(fake_positions(), {999})
    by = seg.set_index("mmsi")
    assert by.loc[100, "mean_sog"] > by.loc[200, "mean_sog"]
    assert by.loc[200, "frac_stopped"] == 1.0
    assert by.loc[300, "min_icebreaker_km"] < 2           # convoy ship is next to icebreaker
    assert by.loc[100, "straightness"] > 0.9
    out = cluster(seg[seg.mmsi != 999], k=3)
    assert out["cluster"].nunique() == 3


def test_build_live_keeps_two_hour_trails_and_names():
    import json
    from collect import build_live, ship_category

    assert ship_category("71", "SOME CARGO") == "cargo"
    assert ship_category(None, "Otso") == "icebreaker"
    assert ship_category(pd.NA, None) == "other"

    meta = parse_vessels([{"mmsi": 1, "name": "OTSO ", "shipType": 99, "destination": pd.NA},
                          {"mmsi": 2, "name": pd.NA, "shipType": 80}], {1, 2}, NOW)
    live = {}
    for i in range(15):                                     # 15 runs, 10 min apart = 140 min
        t = NOW + timedelta(minutes=10 * i)
        pos = parse_locations({"features": [feature(1, 22.0 + 0.01 * i, 64.5, 5.0, ts=t),
                                            feature(2, 21.0, 63.0, 0.0, ts=t)]}, t)
        live = build_live(pos, live, meta if i == 0 else None,
                          {"type": "FeatureCollection", "features": []} if i == 0 else None, t)
        live = json.loads(json.dumps(live))                 # must be valid JSON every time
    ships = {s["mmsi"]: s for s in live["ships"]}
    assert ships[1]["name"] == "OTSO" and ships[1]["category"] == "icebreaker"
    assert ships[2]["name"] is None and ships[2]["category"] == "tanker"
    assert 12 <= len(ships[1]["trail"]) <= 13               # only the last 2 hours
    assert live["dirways"]["type"] == "FeatureCollection"   # kept from the first run
