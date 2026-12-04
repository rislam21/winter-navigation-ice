# Historical analysis: do harsh winters change Baltic shipping?

The live collector covers this winter in detail. This part looks back over **20 winters**,
using free archives, to ask whether harsh ice winters reduce shipping in the Gulf of Bothnia
and make icebreaker waiting times longer.

| Data | Years | What it gives | Script |
|---|---|---|---|
| FMI ice charts (Copernicus `SEAICE_BAL_PHY_L4_MY_011_019`) | 1980 → 2026, daily, 1 km | ice extent, thickness per winter | `download_ice.py`, `ice_severity.py` |
| EMODnet vessel density | 2017–2024, **monthly**, 1 km | cargo + tanker vessel-hours per month | `download_traffic.py emodnet`, `traffic.py` |
| HELCOM shipping traffic intensity | 2006–2024 (no 2017–18), **yearly**, 1 km | ship crossings per year | `download_traffic.py helcom`, `traffic.py` |
| Icebreaker season results (Arctia, Fintraffic) | selected seasons | waiting time, % without waiting, assistances | `season_stats.csv` (by hand, with sources) |

## Run it (on your laptop)

```bash
pip install -r historical/requirements.txt
copernicusmarine login                           # free account, once

python historical/download_ice.py --first 2006 --last 2025    # one file per winter
python historical/ice_severity.py                # -> outputs/winter_severity.csv

python historical/download_traffic.py helcom     # small
python historical/download_traffic.py emodnet    # large (several GB): cargo + tanker
python historical/traffic.py                     # -> outputs/traffic.csv

python historical/compare.py                     # table, correlations, charts
```

Data goes to `historical/data/` and results to `historical/outputs/`. Both are git-ignored, so
keep the raw data in your Seafile folder. Commit only the final charts you want to show.

## How severity is measured

For each winter (Nov–mid June), inside the Gulf of Bothnia box (17–25.8°E, 60.3–66°N):

- **max_extent_km2**: largest area with at least 15% ice cover
- **ice_days**: days with more than 1,000 km² of ice
- **volume_days_km3**: daily ice volume added up over the season (best single severity number)
- **peak_mean_thickness_cm**: mean ice thickness on the day of maximum extent

## How shipping is measured

- **winter_to_summer_ratio** (EMODnet): average monthly cargo+tanker vessel-hours in Dec–Apr,
  divided by the summer before (Jun–Aug). This removes the general growth or decline of traffic.
- **helcom_yearly_crossings**: total crossings in the calendar year that holds that winter's Jan–Apr.

## Be honest about limits

- About 8 winters with monthly traffic and a handful with icebreaker statistics give only
  **hints**, not proof. The script reports n, Pearson r, p-value and Spearman rho for every pair.
- Traffic also depends on the economy, sanctions (Russia trade after 2022) and port changes.
- EMODnet notes that 2024 is less complete (satellite AIS gap from June 2024).
- HELCOM's 2021 and 2022 maps use a different method (all ships ~35 M vs 11–13 M in other years,
  cargo ×4 but passenger lower), so `compare.py` leaves those two years out.
- Fill more rows of `season_stats.csv` from Arctia and Fintraffic end-of-season news, always with a source link.

Sources: Copernicus Marine Service (FMI), EMODnet Human Activities (CC BY 4.0), HELCOM, Arctia.
