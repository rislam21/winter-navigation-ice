# Project log

Every action taken on this project, newest first. Add a new entry for each change:
the date, what was done, why, and anything that needs follow-up.

## Current setup at a glance

| Part | Where | Notes |
|---|---|---|
| Code | `main` branch | collector, analysis, historical scripts, live map |
| Collected data | `data` branch | Parquet per run (`data/ais/date=…/HHMMSS.parquet`), hourly vessel metadata and winter navigation JSON |
| Live map data | `live` branch | `latest.json`, overwritten every run (no history kept) |
| Website | GitHub Pages, `main` → `/docs` | home https://rislam21.github.io/winter-navigation-ice/ · live map `/map.html` |
| Collector schedule | **cron-job.org** job "winter-nav collector", every 10 min | calls the GitHub API `workflow_dispatch` for `collect.yml`; GitHub's own `schedule` is only a backup (unreliable) |
| Access token | GitHub fine-grained token `winter-nav-trigger` | repo `winter-navigation-ice` only, Actions: Read and write. **Expires ~4 March 2027**, renew before then and update the cron-job.org `Authorization` header |
| Backup storage | Seafile (500 GB), `https://seafile.utu.fi`, desktop client with UTU SSO | project folder synced as a library; run task "2. Get latest data" weekly; archive each winter as a GitHub Release |

## Open follow-ups

- [ ] **25 Feb 2027**: renew the GitHub token and update cron-job.org (reminder set)
- [x] **21 Dec 2026**: data checked (healthy, no ice yet)
- [ ] Pull data to the laptop/Seafile and run the first (pre-ice baseline) clustering
- [x] Run the historical analysis on the laptop (`historical/README.md`)
- [ ] Add more icebreaker seasons to `historical/season_stats.csv` (only 3 with waiting times)
- [ ] Add an ice-thickness layer to the live map
- [ ] Email researchers once the first results exist: VTT Jaakko Heinonen (ice) and/or Robin Berglund (VoyStat); also FMI ice service, Aalto/TalTech
- [ ] Add a "Related work" section to the README (VoyStat, IceTrafPrep, IceCast, Chalmers digital twin)

---

## 2026-12-21

- **Three-week check (reminder):** data every day since 5 Dec, 143–149 snapshots/day (target 144), 26 MB in
  total. Last 100 runs all OK. 6 failed runs since 2 Dec (~2,400 runs, 99.8% OK), all temporary: Digitraffic briefly
  answered 403 to the AIS request (2×), GitHub network/connect errors (3×), and one early live-push rejection
  (fixed 7 Dec). No missing days.
- **Ice season not started yet in the data:** no icebreaker routes (dirways) published, and the icebreakers
  in the area (Ale, Frej, Atle, Ymer at Luleå; Voima in the south) are at 0 kn. Bothnian Bay cargo speed is still
  ~10 kn, the same as the Bothnian Sea. The first clustering run will therefore be the **pre-ice baseline**.

## 2026-12-18

- **Bug fixed (charts empty on the live site):** `docs/data/history.json` was never published because the `.gitignore`
  rule `data/` (meant for raw data) also matched `docs/data/`. Added `!docs/data/` and committed the file. The
  20-winter and shipping charts now also show a clear message while loading or if their data can't be loaded,
  instead of empty axes. Lesson: check the live site itself, not only a local copy.
- **Home page redesigned** in a nautical "ice chart" style (Barlow Condensed + IBM Plex Sans, chart-paper and sea
  colours, signal red for icebreakers). The live map is now the full-width header, with every ship drawn on it and
  the title in a chart cartouche; live numbers count up in a bar along the bottom of the map.
- **Three interactive charts** (plain SVG, no chart library; hover, tap and keyboard): *This winter, day by day*
  (cargo speed Bothnian Bay vs Bothnian Sea, share of cargo ships stopped in the Bay, ships in the area),
  *Twenty winters of ice* (ice volume / largest ice area / ice days, with a detail panel and rank for each winter),
  and *Does a harsh winter change shipping?* (waiting time or cargo + tanker traffic against ice volume, with
  trend line and correlation r).
- **New data for the site:** `src/daily_stats.py` runs in every collector run (DuckDB over all Parquet files) and
  writes `stats.json` (daily averages) to the `live` branch, tested live on GitHub (17 days on first run).
  `docs/data/history.json` holds the 20-winter results, and `historical/compare.py` (H7) now rewrites it
  automatically, including EMODnet hours at sea, which then appears as a third option in the shipping chart.
- Tested in a headless browser on desktop and mobile with real data (no errors). Fixed: link colours, axis
  scales, rounded tick values, narrow-screen layout and readable chart text on phones.

## 2026-12-07

- **One failed run** (00:30 UTC, GitHub emailed "All jobs have failed"): the data was collected and saved
  (205 positions), but GitHub briefly rejected the force-push of the live map file (`! [remote rejected] live`).
  1 failure out of the last 100 runs, and the next runs succeeded. Fix: the live push now retries 3 times and only gives a
  warning instead of failing the run, so a temporary GitHub hiccup no longer sends an error email.
  Also updated `actions/checkout` to v5 and `actions/setup-python` to v6 (GitHub is retiring Node 20).

## 2026-12-05

- **Project website built** on GitHub Pages (`docs/`): Home (story, live numbers read from `latest.json`, main
  finding), Live map (moved from `index.html` to `map.html`, with a link back home), Results (both historical
  charts, explanations, honest limits, a placeholder for this winter's live results), Method & data (pipeline
  diagram with Mermaid, step-by-step method, data sources and licences, tools, related work) and About
  (background, why the project, skills shown, GitHub link). Shared `assets/style.css` and `assets/site.js`.
  Checked in a headless browser (desktop + mobile, no errors).
- Added LinkedIn (https://www.linkedin.com/in/rabiul-islam24/) to the About page and the site footer.
- **VTT contacts researched:** VTT's chatbot says there is no confirmed ongoing VTT project matching this one.
  The closest VTT service is "Arctic marine technology and ice mechanics" (ice conditions, ice loads, ice
  modelling; no AIS or traffic analysis). People listed there: Jaakko Heinonen (Principal Scientist, ice research;
  also a speaker at Arctic Outlook 2026), Eeva Mikkola (Research Team Leader), Timo Karlsson (Senior Scientist),
  Mia Toivanen (sales lead). Earlier VTT winter-traffic work (VoyStat, DistAssist) was by Robin Berglund.
- **README "Results so far" section added** with the two final historical charts (`docs/img/severity_by_winter.png`,
  `docs/img/severity_vs_shipping.png`, made on the laptop with H7) and the main finding plus caveats.
- **Historical results, clean version** (2015–16 excluded as incomplete):
  - EMODnet winter/summer cargo+tanker vessel-hours (7 winters 2017–18 to 2023–24): mostly 0.89–0.95;
    the harshest winter, 2023–24, is highest at 1.05. EMODnet measures **time at sea**, not ship counts,
    so slower, waiting ships in ice add hours. That fits longer icebreaker waits (2.6 h in 2019–20 → 6.4 h
    in 2023–24). n is small and one point drives it, so it's a hint, not proof.
  - HELCOM yearly cargo+tanker crossings: weak link to severity; the swings follow the economy.
  - Overall story: **ice doesn't reduce how many ships come; it costs time**. That's what the live
    collector measures this winter. 2024–25 has no EMODnet ratio (data ends Dec 2024).
- **Data-gap rule corrected:** every winter has 48–89 days without charts (no ice in November and late
  spring, so FMI publishes nothing). That's normal, so the rule is now "fewer than 100 chart days", with
  normal winters at ~140–180. Only **2015–16** fails (about 25 chart days of 228, still after re-download),
  so that winter is excluded as incomplete in the Copernicus data. A `chart_days` column was added.
- **Ice units:** the per-day unit check gave false "mixes cm and m" notes (ice-free days look like metres).
  The data is in cm throughout, so units are decided per file again. Fill values are dropped and >3 m ignored.
- **2015–16 ice file is incomplete** (only 16 ice days, almost no thickness data, same before and after the
  unit change). Added a data-gap check: winters with more than 10% of days without data get
  `data_ok = False` and a `DATA GAP` note (also when a winter has under 60 ice days: the Bothnian Bay
  freezes every winter), stay in the table, and are left out of charts and
  correlations. Next: re-download that winter (delete `ice_2015-16.nc`, run H3) and inspect it with
  the H-check task.
- **Bug fixed (EMODnet ratio):** "summer before" mixed June of the following year with July–August of
  the start year (2016–17 got only June 2017, ratio 0.70). Now summer = June–August of the year the
  winter starts in, and a winter is only used when all five months Dec–Apr exist (test added).
- **Open issue:** after the per-day unit fix, 2015–16 dropped to almost no ice volume (was ~770), which
  is not believable. Waiting for the H4 output to inspect that winter's file.
- **EMODnet downloaded** (cargo 09 + tanker 10, 96 monthly maps each, 2017–2024). Two bugs found in the
  terminal output and fixed:
  1. File names use `YYYYMMDD` (`vesseldensity_09_20200101.tif`). The old parser read 2020 as years
     2000–2005 and could not read the others. `parse_period` now understands YYYYMMDD first (tests added).
  2. Winter 2015–16 gave impossible ice values (16 ice days, 535 cm peak thickness). Ice files can mix
     units between days (percent vs fraction, cm vs m), so units are now detected **day by day**, fill
     values are dropped, thickness above 3 m is ignored, and each winter prints a `[check: …]` note when
     something was corrected. Re-run H4, H6 and H7.
- **Result: cargo + tanker traffic vs winter severity** (HELCOM, 2006–2024 without 2017, 2018, 2021, 2022):
  values 6.9–8.5 million, only a weak downward slope with ice volume. The biggest drops match the
  economy, not the ice: 2008–09 (2009 financial crisis) is lowest, 2006–07 and 2007–08 (pre-crisis boom)
  are highest, and 2010–11 (harshest winter) is high. Interpretation: the yearly amount of shipping is set
  by the economy, and ice shows up in delays (waiting times, speed) rather than in fewer ships.
  Next: more icebreaker seasons in `season_stats.csv`, monthly winter traffic (EMODnet), and this winter's
  live speeds.
- **HELCOM data checked line by line** (`traffic.csv`): every year 2006–2024 has an all-ships file plus
  per-type files, so all years had been double-counted (fixed: all-ships file only). The 2021 and 2022
  maps use a different method (all ships ~35 M vs 11–13 M in other years, cargo ×4 but passenger
  lower), so they are **left out** of the comparison (`HELCOM_NOT_COMPARABLE`). Added
  **cargo + tanker crossings** per year, the traffic most affected by ice. The chart now shows that
  instead of all ships. Tests updated.
- **First charts (H7)** and findings: harshest winters 2010–11, 2009–10, 2023–24, 2012–13; mildest
  2014–15, 2007–08, 2019–20; no steady trend, big swings. Icebreaker waiting time rises with severity
  (2.6 h in 2019–20, 4.8 h in 2024–25, 6.4 h in 2023–24), but only 3 winters, so it's a hint.
  Yearly ship traffic shows no link to severity.
- **Bug fixed:** HELCOM gives one all-ships file plus one file per ship type from 2019 on, and the
  per-type files were added on top. 2020–21 and 2021–22 looked ~3x too high. `compare.py` now
  keeps only the all-ships file per year (test added). Re-run H7 only.
- **First historical result (H3 + H4):** 20 winters of FMI ice data downloaded (2006–07 to 2025–26) and
  turned into `historical/outputs/winter_severity.csv`. Max ice extent in the Gulf of Bothnia box ranged
  from ~29,000 km² (2015–16) and ~36,000 km² (2019–20, matching the record-mild Baltic winter) to
  97,844 km², the whole box frozen, in 2009–10, 2010–11, 2012–13 and 2023–24.
- **Fix:** max extent hits a ceiling when the whole gulf freezes, so it can't rank the harshest winters.
  `compare.py` now uses total ice volume over the winter (`volume_days_km3`) for the charts when
  available, and falls back to max extent.
- **Seafile:** added `historical/data/` to `seafile-ignore.txt`. Raw historical downloads (ice charts
  ~2–6 GB, EMODnet several GB) can be downloaded again, so they are not synced; results in
  `historical/outputs/` are still backed up. Estimate for task H3 (ice 2006–2025): ~30 min–2 h, ~2–6 GB.
- **GitHub "About" box filled in** (by hand, repo settings can't be changed through the API proxy):
  description and website (live map). Topics still to add.
- **Historical analysis made one-click:** added VS Code tasks H1–H7 (install libraries, Copernicus login,
  download ice 2006–2025, winter severity, HELCOM traffic, traffic sums, compare + charts) and
  H-extra (EMODnet, large). Documented in `LOCAL_SETUP.md`. Decision: start with ice + HELCOM, leave
  EMODnet (several GB, would also sync to Seafile) for later.
- **Local VS Code setup added** so the project runs on the Windows laptop: `.vscode/` (recommended
  extensions, settings, one-click tasks), `scripts/setup.ps1` (creates `.venv`, installs
  `requirements-dev.txt`), `scripts/update_data.ps1` (downloads/updates the `data` branch into
  `data-branch/`), `scripts/summary.py` (DuckDB overview), `notebooks/explore.ipynb` (starter notebook),
  `seafile-ignore.txt`, and the guide `LOCAL_SETUP.md`. macOS/Linux versions: `scripts/*.sh`.
- Decisions: no DuckDB account is needed (it is a library). Seafile backup works by keeping the project
  folder in the Seafile sync area. No Seafile credentials are shared.
- Delivered as `winter-navigation-ice.zip` (includes git history, so `git pull` works).
- **Seafile backup set up:** installed the Seafile desktop client and connected it to `https://seafile.utu.fi`
  with UTU single sign-on (the normal email/password login does not work for SSO accounts; use the
  "Single Sign On" button). The project folder is synced as a Seafile library.
- **Local setup confirmed working** on the Windows laptop (Dell7520): VS Code tasks 1 (setup `.venv`),
  2 (download data) and 3 (DuckDB summary) ran successfully.

## 2026-12-04

- **Pipeline diagram updated** to match the current setup, in two places:
  the README now has a Mermaid diagram (GitHub draws it automatically), and the Claude whiteboard
  "Winter navigation data pipeline" got new boxes for the cron-job.org timer, the live map (GitHub Pages)
  and the historical archives. The collector box now says "every 10 min" (was wrongly "every 5 min"),
  Parquet is "one file per run (data branch)", and the dashboard is marked as planned.
- **Problem found:** GitHub's built-in scheduler had started the collector only twice in two days
  (expected every 10 minutes). Only 4 data snapshots existed (2–4 Dec).
- **Fix:** created a GitHub fine-grained personal access token `winter-nav-trigger`
  (only this repo, Actions: Read and write, 90 days, expires ~4 March 2027).
- Set up a free **cron-job.org** job "winter-nav collector" that POSTs to
  `https://api.github.com/repos/rislam21/winter-navigation-ice/actions/workflows/collect.yml/dispatches`
  every 10 minutes (headers: Authorization Bearer token, Accept `application/vnd.github+json`,
  `X-GitHub-Api-Version: 2022-11-28`, Content-Type JSON; body `{"ref":"main"}`).
  Test run returned **204** and a successful run appeared on GitHub at 21:26 UTC.
- Reminder set for 25 Feb 2027 to renew the token.
- Checked GitHub storage limits: files < 100 MB, repo ideally < 1 GB. Estimate ~300–400 MB per winter,
  so plan to archive each winter as a GitHub Release + Seafile and reset the `data` branch.
- Started this project log.

## 2026-12-03

- **Live map fixes:** switched base map from CARTO (now requires an API key) to OpenStreetMap
  (greyed so ships stand out), map now opens fitted to the Gulf of Bothnia, fixed the mobile ☰ button
  overlapping the icebreaker list, renamed "Icebreakers at sea" → "Icebreakers in the area".
- Enabled **GitHub Pages** (Settings → Pages → `main` / `/docs`). Site confirmed working.
- **Live map added:** `docs/index.html` (Leaflet). Shows ships by type, heading arrows, 2-hour trails,
  icebreakers, dirways, live stats (ships, moving, average cargo/tanker speed Bothnian Bay vs Bothnian Sea).
  The collector now also writes `latest.json` to the `live` branch (force-pushed, single commit).
  First real file: 252 ships, 243 named, icebreakers Polaris, Frej, Ale, Ymer in port.
- **Historical analysis added** (`historical/`): ice severity per winter from Copernicus
  `SEAICE_BAL_PHY_L4_MY_011_019`; EMODnet monthly vessel density (2017–2024) and HELCOM yearly traffic
  (2006–2024); `season_stats.csv` with icebreaker season results (2019–20, 2020–21, 2023–24, 2024–25,
  2025–26, each with source); `compare.py` for correlations and charts. Tested offline with synthetic data.
- **Collector live:** created public repo `rislam21/winter-navigation-ice`, installed the Claude GitHub App
  on it, pushed the code. First run: 253 ships, 244 vessel metadata rows; winter navigation files empty
  (season not started yet).
- Reminder set for 21 Dec 2026 to check the data and run the first clustering.
- Whiteboard of the pipeline created in Claude.

## 2026-12-02 / 2026-12-03 (planning)

- Project idea chosen after the Arctic Outlook 2026 / LeaderSHIP event description:
  "How ice changes ship behaviour in the Gulf of Bothnia".
- Data sources chosen: Fintraffic Digitraffic AIS + winter navigation API (CC 4.0 BY),
  FMI ice charts via Copernicus Marine.
- Storage plan: Parquet files queried with DuckDB, backup in Seafile, code on GitHub.
- Related research found: VTT VoyStat (2006–07 ship travel times in ice), IceTrafPrep, ISABELIA/IceCast,
  DistAssist, EEDI study; Chalmers AI-augmented ship traffic digital twin (2026–2027).
- Longer-term ideas: open citable dataset (Zenodo DOI), Python package, live dashboard,
  transit-time estimator, "digital twin lite".
