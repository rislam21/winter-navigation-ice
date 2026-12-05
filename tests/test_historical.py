"""Offline tests for the historical analysis with synthetic data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "historical"))
from common import cell_area_km2, parse_period, winter_label  # noqa: E402
from compare import build_table, correlations, plots  # noqa: E402
from ice_severity import severity_from_arrays  # noqa: E402
from traffic import window_sum  # noqa: E402


def test_winter_label():
    assert winter_label(2019, 12) == "2019-20"
    assert winter_label(2020, 3) == "2019-20"
    assert winter_label(1999, 12) == "1999-00"


def test_parse_period():
    assert parse_period("vd_2019_01_cargo.tif") == (2019, 1)
    assert parse_period("vesseldensity_09_20200101.tif") == (2020, 1)
    assert parse_period("vesseldensity_10_20171201.tif") == (2017, 12)
    assert parse_period("2020 All shiptype AIS Shipping Density.tif") == (2020, None)
    assert parse_period("EMODnet_201912.tif") == (2019, 12)
    assert parse_period("2015.tif") == (2015, None)
    assert parse_period("ShipDensity_2021_All.tif") == (2021, None)
    assert parse_period("readme.txt") == (None, None)


def test_cell_area_is_about_one_degree_box():
    lat = np.arange(64.0, 65.0, 0.01)
    lon = np.arange(22.0, 23.0, 0.01)
    total = cell_area_km2(lat, lon).sum()
    expected = 111.32 * 111.32 * np.cos(np.radians(64.5))   # ~5,300 km2
    assert abs(total - expected) / expected < 0.02


def test_severity_peaks_on_coldest_day():
    lat, lon = np.linspace(64, 65, 20), np.linspace(22, 23, 20)
    times = pd.date_range("2020-01-01", periods=5).values
    conc = np.zeros((5, 20, 20))
    conc[1, :10] = 100          # percent, half the area
    conc[3] = 100               # whole area on day 4 -> peak
    thick = np.where(conc > 0, 40.0, 0.0)   # cm
    conc[:, 0, 0] = np.nan      # land cell
    r = severity_from_arrays(times, lat, lon, conc, thick, min_extent_km2=100)
    assert r["date_of_max"] == "2020-01-04"
    assert r["ice_days"] == 2
    assert 4000 < r["max_extent_km2"] < 6500
    assert abs(r["peak_mean_thickness_cm"] - 40) < 1e-6
    assert r["max_volume_km3"] > 0


def test_window_sum_ignores_nodata():
    assert window_sum(np.array([[1.0, -9999.0], [np.nan, 2.0]]), nodata=-9999) == 3.0


def fake_inputs():
    winters = ["2017-18", "2018-19", "2019-20", "2020-21", "2021-22"]
    extent = [120e3, 90e3, 37e3, 80e3, 60e3]
    severity = pd.DataFrame({"max_extent_km2": extent, "ice_days": [150, 130, 90, 125, 110]},
                            index=pd.Index(winters, name="winter"))
    rows = []
    for (w, e) in zip(winters, extent):
        start = int(w[:4])
        for m in (6, 7, 8):
            rows.append({"source": "emodnet", "ship_type": "09", "year": start, "month": m, "value": 1000.0})
        for y, m in [(start, 12), (start + 1, 1), (start + 1, 2), (start + 1, 3), (start + 1, 4)]:
            rows.append({"source": "emodnet", "ship_type": "09", "year": y, "month": m, "value": 1000 - e / 400})
        rows.append({"source": "helcom", "ship_type": "all", "year": start + 1, "month": None, "value": 5e5})
    stats = pd.DataFrame({"season": ["2019-20", "2020-21"], "avg_wait_hours": [2.6, 4.0],
                          "source": ["a", "b"]})
    return severity, pd.DataFrame(rows), stats


def test_table_correlations_and_plots(tmp_path):
    table = build_table(*fake_inputs())
    assert table.loc["2019-20", "avg_wait_hours"] == 2.6
    assert table.loc["2017-18", "winter_to_summer_ratio"] < table.loc["2019-20", "winter_to_summer_ratio"]
    corr = correlations(table)
    row = corr[(corr.severity == "max_extent_km2") & (corr.outcome == "winter_to_summer_ratio")].iloc[0]
    assert row.pearson_r < -0.99          # harsher winter -> relatively less traffic (by construction)
    plots(table, tmp_path)
    assert (tmp_path / "severity_by_winter.png").exists()
    assert (tmp_path / "severity_vs_shipping.png").exists()


def test_helcom_counts_each_year_once_and_skips_2021_2022():
    from compare import file_ship_type, winter_traffic
    assert file_ship_type("2021_Cargo_AIS_Shipping_Density.tif") == "cargo"
    assert file_ship_type("2020 Tanker AIS Shipping Density.tif") == "tanker"
    assert file_ship_type("2020 All shiptype AIS Shipping Density.tif") == "all"
    assert file_ship_type("all_shiptypes_all_months2023.tif") == "all"
    assert file_ship_type("CARGO_all_months_2023.tif") == "cargo"
    assert file_ship_type("2006 Unknown AIS Shiping density.tif") == "unknown"
    rows = [
        {"source": "helcom", "year": 2020, "month": None, "value": 100.0, "file": "2020 All shiptype AIS Shipping Density.tif"},
        {"source": "helcom", "year": 2020, "month": None, "value": 50.0, "file": "2020 Cargo AIS Shipping Density.tif"},
        {"source": "helcom", "year": 2020, "month": None, "value": 20.0, "file": "2020 Tanker AIS Shipping Density.tif"},
        {"source": "helcom", "year": 2020, "month": None, "value": 30.0, "file": "2020 Passenger AIS Shipping Density.tif"},
        {"source": "helcom", "year": 2021, "month": None, "value": 350.0, "file": "2021_All_shiptype_AIS_Shipping_Density.tif"},
        {"source": "helcom", "year": 2023, "month": None, "value": 110.0, "file": "all_shiptypes_all_months2023.tif"},
        {"source": "helcom", "year": 2023, "month": None, "value": 55.0, "file": "CARGO_all_months_2023.tif"},
    ]
    t = winter_traffic(pd.DataFrame(rows))
    assert t.loc["2019-20", "helcom_yearly_crossings"] == 100.0
    assert t.loc["2019-20", "helcom_cargo_tanker_crossings"] == 70.0
    assert "2020-21" not in t.index                       # 2021 data not comparable
    assert t.loc["2022-23", "helcom_yearly_crossings"] == 110.0


def test_severity_handles_mixed_units_per_day():
    lat, lon = np.linspace(64, 65, 10), np.linspace(22, 23, 10)
    times = pd.date_range("2016-01-01", periods=4).values
    conc = np.zeros((4, 10, 10))
    conc[0] = 100.0        # percent
    conc[1] = 1.0          # fraction, same full cover
    conc[2] = 0.9          # fraction
    thick = np.zeros((4, 10, 10))
    thick[0] = 40.0        # cm
    thick[1] = 0.4         # m
    thick[2] = 0.3         # m
    thick[2, 0, 0] = 9.0   # impossible value -> ignored
    r = severity_from_arrays(times, lat, lon, conc, thick, min_extent_km2=100)
    assert r["ice_days"] == 3                       # all three icy days count
    assert abs(r["peak_mean_thickness_cm"] - 40) < 1e-6
    assert "mixes" in r["notes"]


def test_summer_is_june_to_august_of_the_start_year():
    from compare import winter_traffic
    rows = []
    for m in range(1, 13):
        for y in (2017, 2018):
            v = 100.0 if m in (6, 7, 8) and y == 2017 else (50.0 if m in (6, 7, 8) else 80.0)
            rows.append({"source": "emodnet", "ship_type": "09", "year": y, "month": m, "value": v})
    t = winter_traffic(pd.DataFrame(rows))
    assert t.loc["2017-18", "summer_vessel_hours_per_month"] == 100.0     # Jun-Aug 2017
    assert abs(t.loc["2017-18", "winter_to_summer_ratio"] - 0.8) < 1e-9
    assert "2016-17" not in t["winter_vessel_hours_per_month"].dropna().index   # no Dec 2016 -> incomplete
