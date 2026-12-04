# How ice changes ship behaviour in the Gulf of Bothnia

Every winter, ships sailing to northern Finnish and Swedish ports have to cross hundreds of
kilometres of sea ice, often behind an icebreaker. This project collects open ship-tracking
(AIS), icebreaker and ice-chart data for a full winter. It then measures how ships actually
behave in ice: sailing freely, following an icebreaker in a convoy, waiting, or crawling slowly.

**Author:** Rabiul Islam · MSc Data Analytics, University of Turku

**Live map:** https://rislam21.github.io/winter-navigation-ice/ (ships and icebreakers, updated every 10 minutes)

Every change to the project is recorded in [`PROJECT_LOG.md`](PROJECT_LOG.md).

## Pipeline

```mermaid
flowchart LR
  subgraph S["1. Data sources (free)"]
    A["Digitraffic AIS<br/>ship positions"]
    W["Winter navigation API<br/>icebreakers, dirways"]
    I["FMI ice charts<br/>via Copernicus"]
  end
  T["cron-job.org timer<br/>every 10 min"] --> C["2. Collector<br/>GitHub Actions"]
  A --> C
  W --> C
  C --> P
  C --> L["Live map<br/>GitHub Pages"]
  subgraph ST["3. Storage"]
    P["Parquet files<br/>data branch"] --> SF["Seafile 500 GB<br/>backup"]
    P --> D["DuckDB<br/>SQL over Parquet"]
  end
  I --> D
  H["Historical archives<br/>ice, EMODnet, HELCOM 2006→"] --> AN
  D --> AN["4. Analysis<br/>clustering + prediction"]
  AN --> R["5. Results dashboard<br/>planned"]
```

Live map: https://rislam21.github.io/winter-navigation-ice/ · Whiteboard version of this diagram:
https://claude.ai/artifact/Km7NY1eGybHitQaF32iCzR

| Part | Tool | Runs where |
|---|---|---|
| Collect ship positions + icebreaker data | `src/collect.py` | GitHub Actions, started every 10 min by cron-job.org, free |
| Store | Parquet files on the `data` branch, backed up to Seafile | GitHub + your laptop |
| Ice thickness | `src/get_ice.py` (Copernicus Marine) | your laptop, once a month |
| Query + analysis | DuckDB, pandas, scikit-learn (`src/analyze.py`) | your laptop |

## Data layout (on the `data` branch)

```
data/ais/date=2026-12-03/101000.parquet        ship positions, one file per run
data/vessels/date=2026-12-03/10.parquet        ship names, types, sizes (hourly)
data/winternav/date=2026-12-03/10_dirways.json.gz   icebreaker routes (hourly, raw)
data/winternav/date=2026-12-03/10_vessels.json.gz   icebreaker info (hourly, raw)
```

Query everything at once with DuckDB:

```sql
SELECT date, count(*) AS positions, count(DISTINCT mmsi) AS ships
FROM read_parquet('data/ais/*/*.parquet', hive_partitioning = true)
GROUP BY date ORDER BY date;
```

## Setup (one time, about 10 minutes)

1. Create a **public** GitHub repo called `winter-navigation-ice` and upload these files
   (public repos get unlimited free GitHub Actions minutes).
2. Open the **Actions** tab, choose *Collect winter navigation data* → **Run workflow**.
   The first run creates the `data` branch. After that, it runs by itself every 10 minutes.
3. If the push step fails with a permission error: *Settings → Actions → General →
   Workflow permissions → Read and write permissions*.

## Working on your laptop

Step-by-step for Windows + VS Code: [`LOCAL_SETUP.md`](LOCAL_SETUP.md).

```bash
# Get the data into your Seafile folder (first time)
git clone --branch data --single-branch https://github.com/rislam21/winter-navigation-ice.git ~/Seafile/winter-nav-data
# Update it (e.g. weekly)
cd ~/Seafile/winter-nav-data && git pull

# Analyse
pip install -r requirements.txt
python src/analyze.py --data ~/Seafile/winter-nav-data/data --k 4
```

`analyze.py` cuts each ship's track into 1-hour segments and computes speed, stops, distance,
straightness, turning and distance to the nearest icebreaker. It then clusters the segments
into behaviour groups. Name the clusters by reading `outputs/cluster_summary.csv`.

## Tests

```bash
pytest -q tests     # offline, uses fake API responses
```

## Historical analysis (2006 → today)

The `historical/` folder looks back over about 20 winters using free archives: FMI ice charts,
EMODnet monthly vessel density and HELCOM yearly traffic maps. It also uses icebreaker season
results. The question is whether harsh winters reduce shipping and make icebreaker waits
longer. See [`historical/README.md`](historical/README.md).

## Roadmap

- [x] Collector + automatic schedule
- [x] Behaviour segments + clustering
- [x] Historical scripts: winter severity 2006→, shipping density, icebreaker statistics
- [ ] Run the historical analysis and publish the charts
- [ ] Join ice thickness to every segment (by position and day)
- [ ] Model: how much ice slows ships, by ship size/type
- [x] Live map (GitHub Pages, `docs/index.html`)
- [ ] Ice thickness layer on the live map
- [ ] Dashboard: winter map of delays and bottlenecks

## Data sources and licences

- Ship positions, vessel metadata, winter navigation: **Source: Fintraffic / digitraffic.fi, license CC 4.0 BY**
- Sea ice: Finnish Meteorological Institute via Copernicus Marine Service (free, registration required)
- Historical traffic: EMODnet Human Activities vessel density (CC BY 4.0), HELCOM shipping traffic intensity
