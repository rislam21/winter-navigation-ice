"""
Put it together: do harsh winters change shipping and icebreaker performance?

Inputs (from the other scripts):
    historical/outputs/winter_severity.csv
    historical/outputs/traffic.csv
    historical/season_stats.csv          (icebreaker season results, filled by hand)
Outputs:
    historical/outputs/history_table.csv   one row per winter
    historical/outputs/correlations.csv
    historical/outputs/severity_by_winter.png
    historical/outputs/severity_vs_shipping.png
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from common import winter_label

WINTER_MONTHS = (12, 1, 2, 3, 4)
SUMMER_MONTHS = (6, 7, 8)


SHIP_TYPES = ("cargo", "container", "fishing", "other", "passenger", "rorocargo", "service",
              "tanker", "unknown")


def file_ship_type(name: str) -> str:
    """'2021_Cargo_AIS_Shipping_Density.tif' -> 'cargo'; 'all_shiptypes_all_months2023.tif' -> 'all'."""
    n = str(name).lower().replace(" ", "_")
    if "all_shiptype" in n or "all shiptype" in n:
        return "all"
    for t in SHIP_TYPES:
        if f"_{t}_" in f"_{n}":
            return t
    return "all"


# HELCOM's 2021 and 2022 maps were made with a different method: all ships ~35 million vs 11-13 million
# in every other year, cargo ~4x higher but passenger traffic lower. Not comparable, so left out.
HELCOM_NOT_COMPARABLE = {2021, 2022}


def helcom_by_type(yearly: pd.DataFrame) -> pd.DataFrame:
    """From 2006 HELCOM ships one file for all ships plus one per ship type. Return per year:
    all ships (the all-ships file only, never summed with the per-type files) and cargo + tanker."""
    if yearly.empty:
        return pd.DataFrame()
    if "file" in yearly:
        yearly = yearly.assign(file_type=yearly["file"].map(file_ship_type))
    else:
        yearly = yearly.assign(file_type="all")
    yearly = yearly[~yearly["year"].astype(int).isin(HELCOM_NOT_COMPARABLE)]
    out = pd.DataFrame({
        "helcom_yearly_crossings": yearly[yearly["file_type"] == "all"].groupby("year")["value"].sum(),
        "helcom_cargo_tanker_crossings": yearly[yearly["file_type"].isin(["cargo", "tanker"])]
                                         .groupby("year")["value"].sum(),
    })
    out = out.replace(0, np.nan)
    # the calendar year holds Jan-Apr of the winter that started the year before
    out.index = [winter_label(int(yr), 1) for yr in out.index]
    return out


def winter_traffic(traffic: pd.DataFrame) -> pd.DataFrame:
    """Per winter: EMODnet winter/summer traffic ratio and HELCOM yearly crossings."""
    out = []
    monthly = traffic[(traffic["source"] == "emodnet") & traffic["month"].notna()].copy()
    if len(monthly):
        monthly["month"] = monthly["month"].astype(int)
        tot = monthly.groupby(["year", "month"])["value"].sum().reset_index()
        tot["winter"] = [winter_label(y, m) for y, m in zip(tot["year"], tot["month"])]
        w = tot[tot["month"].isin(WINTER_MONTHS)].groupby("winter")["value"].mean()
        # the summer before a winter = June-August of the year the winter starts in
        summer = tot[tot["month"].isin(SUMMER_MONTHS)]
        s = summer.groupby("year")["value"].mean()
        s.index = [f"{int(y)}-{(int(y) + 1) % 100:02d}" for y in s.index]
        # a winter needs all five months (Dec-Apr) to be compared fairly
        n = tot[tot["month"].isin(WINTER_MONTHS)].groupby("winter")["month"].nunique()
        w = w[n.reindex(w.index) == len(WINTER_MONTHS)]
        out.append(pd.DataFrame({"winter_vessel_hours_per_month": w,
                                 "summer_vessel_hours_per_month": s}))
    h = helcom_by_type(traffic[traffic["source"] == "helcom"])
    if len(h):
        out.append(h)
    if not out:
        return pd.DataFrame()
    df = pd.concat(out, axis=1)
    if "winter_vessel_hours_per_month" in df:
        df["winter_to_summer_ratio"] = df["winter_vessel_hours_per_month"] / df["summer_vessel_hours_per_month"]
    return df


SEVERITY_COLS = ("max_extent_km2", "ice_days", "mean_extent_km2", "max_volume_km3",
                 "volume_days_km3", "peak_mean_thickness_cm")


def build_table(severity: pd.DataFrame, traffic: pd.DataFrame, stats: pd.DataFrame) -> pd.DataFrame:
    table = severity.copy()
    if "data_ok" in table:   # winters with gaps in the ice file are kept in the table but not analysed
        bad = ~table["data_ok"].astype(str).str.lower().isin(["true", "1"])
        for c in SEVERITY_COLS:
            if c in table:
                table.loc[bad, c] = np.nan
    table.index.name = "winter"
    t = winter_traffic(traffic)
    if len(t):
        table = table.join(t, how="outer")
    s = stats.set_index("season").drop(columns=["source"], errors="ignore")
    return table.join(s, how="outer").sort_index()


def correlations(table: pd.DataFrame, min_n: int = 4) -> pd.DataFrame:
    from scipy.stats import pearsonr, spearmanr

    sev = [c for c in ("volume_days_km3", "max_extent_km2", "ice_days") if c in table]
    targets = [c for c in ("winter_to_summer_ratio", "helcom_yearly_crossings",
                           "helcom_cargo_tanker_crossings", "avg_wait_hours",
                           "pct_without_waiting", "assistances", "icebreaker_operating_days") if c in table]
    rows = []
    for a in sev:
        for b in targets:
            d = table[[a, b]].apply(pd.to_numeric, errors="coerce").dropna()
            if len(d) < min_n or d[a].nunique() < 2 or d[b].nunique() < 2:
                continue
            r, p = pearsonr(d[a], d[b])
            rho, _ = spearmanr(d[a], d[b])
            rows.append({"severity": a, "outcome": b, "n_winters": len(d),
                         "pearson_r": round(r, 2), "p_value": round(p, 3), "spearman_rho": round(rho, 2)})
    return pd.DataFrame(rows)


def severity_column(table: pd.DataFrame) -> tuple[str, str, float]:
    """Best available severity measure: total ice volume over the winter, else max extent.
    Max extent saturates when the whole Gulf of Bothnia freezes, so volume ranks harsh winters better."""
    if "volume_days_km3" in table and table["volume_days_km3"].notna().sum() >= 2:
        return "volume_days_km3", "Ice volume over the winter (km³·days)", 1.0
    return "max_extent_km2", "Max ice extent (1000 km²)", 1000.0


def plots(table: pd.DataFrame, out: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    col, label_x, scale = severity_column(table)
    if col in table:
        sev = table[col].dropna() / scale
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.bar(sev.index, sev.values, color="#4a7fb5")
        ax.set_ylabel(label_x)
        ax.set_title("Gulf of Bothnia: how severe was each winter?")
        ax.tick_params(axis="x", rotation=60)
        fig.tight_layout()
        fig.savefig(out / "severity_by_winter.png", dpi=150)
        plt.close(fig)

    pairs = [(c, lbl) for c, lbl in (("winter_to_summer_ratio", "Winter / summer cargo+tanker traffic"),
                                     ("avg_wait_hours", "Avg. icebreaker waiting time (h)"),
                                     ("helcom_cargo_tanker_crossings",
                                      "HELCOM yearly cargo + tanker crossings"))
             if c in table and table[c].notna().sum() >= 2 and col in table]
    if pairs:
        fig, axes = plt.subplots(1, len(pairs), figsize=(5 * len(pairs), 4), squeeze=False)
        for ax, (ycol, label) in zip(axes[0], pairs):
            d = table[[col, ycol]].apply(pd.to_numeric, errors="coerce").dropna()
            x = d[col] / scale
            ax.scatter(x, d[ycol], color="#c0504d")
            for w, xv, yv in zip(d.index, x, d[ycol]):
                ax.annotate(w, (xv, yv), fontsize=7, xytext=(3, 3), textcoords="offset points")
            if len(d) >= 3:
                k, b = np.polyfit(x, d[ycol], 1)
                xs = np.linspace(x.min(), x.max(), 10)
                ax.plot(xs, k * xs + b, color="grey", linestyle="--")
            ax.set_xlabel(label_x)
            ax.set_ylabel(label)
        fig.suptitle("Harsher winter, different shipping?")
        fig.tight_layout()
        fig.savefig(out / "severity_vs_shipping.png", dpi=150)
        plt.close(fig)


SITE_FIELDS = {"max_extent_km2": "max_extent_km2", "ice_days": "ice_days", "volume_days_km3": "ice_volume",
               "peak_mean_thickness_cm": "peak_thickness_cm", "date_of_max": "date_of_max",
               "helcom_cargo_tanker_crossings": "cargo_tanker_crossings", "avg_wait_hours": "wait_hours",
               "pct_without_waiting": "pct_without_waiting", "winter_to_summer_ratio": "hours_ratio"}


def export_site_json(table: pd.DataFrame, path: Path) -> None:
    """Write the data behind the website's interactive charts (docs/data/history.json)."""
    import json

    winters = []
    for w, row in table.iterrows():
        r = {"winter": str(w)}
        for col, key in SITE_FIELDS.items():
            if col in table and pd.notna(row.get(col)):
                v = row[col]
                r[key] = v if isinstance(v, str) else round(float(v), 3)
        if len(r) > 1:
            winters.append(r)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "source": "historical/compare.py outputs (FMI/Copernicus ice, EMODnet and HELCOM traffic, Arctia/Fintraffic)",
        "excluded": {"2015-16 ice": "incomplete Copernicus file", "HELCOM 2017-2018": "not published",
                     "HELCOM 2021-2022": "different method"},
        "winters": winters}, indent=1))
    print(f"Website data updated: {path}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="historical/outputs")
    ap.add_argument("--stats", default="historical/season_stats.csv")
    args = ap.parse_args()
    out = Path(args.dir)

    sev_path, tr_path = out / "winter_severity.csv", out / "traffic.csv"
    severity = pd.read_csv(sev_path, index_col="winter") if sev_path.exists() else pd.DataFrame()
    traffic = pd.read_csv(tr_path) if tr_path.exists() else pd.DataFrame(columns=["source", "year", "month", "value"])
    table = build_table(severity, traffic, pd.read_csv(args.stats))
    table.to_csv(out / "history_table.csv")
    corr = correlations(table)
    corr.to_csv(out / "correlations.csv", index=False)
    plots(table, out)
    export_site_json(table, Path(__file__).resolve().parents[1] / "docs" / "data" / "history.json")
    print(table.round(2).to_string())
    print("\nCorrelations (few winters -> treat as hints, not proof):")
    print(corr.to_string(index=False) if len(corr) else "  not enough overlapping winters yet")


if __name__ == "__main__":
    main()
