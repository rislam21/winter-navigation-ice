# Run the project on your own computer (Windows + VS Code)

## What you need (once)

- **Python 3.11 or newer**: https://www.python.org/downloads/ (tick **"Add python.exe to PATH"** when installing)
- **Git for Windows**: https://git-scm.com/download/win
- **VS Code**: https://code.visualstudio.com
- No DuckDB account: DuckDB is a free Python library, installed by the setup.

## Where to put the folder

Put this folder **inside your Seafile sync area** (or sync the folder itself as a Seafile library).
Then the collected data is backed up to your 500 GB Seafile automatically.
`seafile-ignore.txt` stops Seafile from syncing the large `.venv` folder.
You never need to share Seafile passwords with anyone.

## First time (about 5 minutes)

1. Open VS Code → **File → Open Folder…** → choose this folder `winter-navigation-ice`.
2. Accept **"Install recommended extensions"** (Python, Jupyter).
3. **Terminal → Run Task… → 1. Setup (first time only)**.
   This creates `.venv` and installs pandas, DuckDB, scikit-learn, matplotlib, Jupyter and pytest.
4. **Terminal → Run Task… → 2. Get latest data from GitHub**.
   This downloads the collected data into `data-branch\data\`.

## Every time you work on it

| Task (Terminal → Run Task…) | What it does |
|---|---|
| 2. Get latest data from GitHub | Downloads the newest data (only new files) |
| 3. Data summary (DuckDB) | Prints data per day, speeds in the Bothnian Bay vs the Bothnian Sea, most-seen ships |
| 4. Run analysis (clustering) | Ship-behaviour clusters → `outputs\cluster_summary.csv` |
| Run tests | Checks the code still works |
| Get code updates (git pull) | Gets code changes made on GitHub |

Or open **`notebooks/explore.ipynb`**, choose the **.venv** kernel (top right) and run cells with Shift+Enter.

## Historical analysis (optional, any time)

First run **Get code updates (git pull)** if these tasks are missing. You also need a free
Copernicus account: https://marine.copernicus.eu

| Task | What it does |
|---|---|
| H1. Historical: install libraries (once) | xarray, rasterio, copernicusmarine, scipy |
| H2. Historical: Copernicus login (once) | type your Copernicus username + password in the terminal |
| H3. Historical: download ice data 2006-2025 | one file per winter into `historical\data\ice` (can take a while) |
| H4. Historical: winter severity from ice | `historical\outputs\winter_severity.csv` |
| H5. Historical: download HELCOM traffic (small) | yearly ship traffic maps 2006-2024 |
| H6. Historical: sum traffic in the Gulf of Bothnia | `historical\outputs\traffic.csv` |
| H7. Historical: compare + charts | table, correlations and two charts in `historical\outputs` |
| H-extra. … EMODnet (LARGE) | monthly maps, several GB. Leave for later, it also syncs to Seafile |

Run them in order H1 to H7. Each one can be re-run safely, and finished downloads are skipped.

## Where the data lives

```
GitHub (cloud, main copy)          your computer                       Seafile (backup)
data branch  ── task 2 ──►  winter-navigation-ice\data-branch\data  ── auto sync ──►  500 GB
```

- `data-branch\data\ais\date=YYYY-MM-DD\HHMMSS.parquet`: ship positions, one file per run
- `data-branch\data\vessels\...`: ship names and types (hourly)
- `data-branch\data\winternav\...`: icebreaker data (hourly, raw JSON)

## If something goes wrong

- "python is not recognized": reinstall Python and tick "Add python.exe to PATH", then restart VS Code.
- "running scripts is disabled": the tasks already use `-ExecutionPolicy Bypass`. Run them through **Run Task**.
- Notebook can't find the kernel: Ctrl+Shift+P → "Python: Select Interpreter" → `.venv`.
