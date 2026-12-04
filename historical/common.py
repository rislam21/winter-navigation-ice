"""Shared settings and helpers for the historical analysis."""
from __future__ import annotations

import re

import numpy as np

# Same area as the live collector: Gulf of Bothnia (Bothnian Sea + Quark + Bothnian Bay)
BBOX = {"lon_min": 17.0, "lon_max": 25.8, "lat_min": 60.3, "lat_max": 66.0}
KM_PER_DEG = 111.32


def winter_label(year: int, month: int) -> str:
    """July 2019 - June 2020 belong to winter '2019-20'."""
    start = year if month >= 7 else year - 1
    return f"{start}-{(start + 1) % 100:02d}"


def cell_area_km2(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Area of each cell of a regular lat/lon grid, shape (len(lat), len(lon))."""
    dlat = np.abs(np.gradient(lat)) if len(lat) > 1 else np.array([0.01])
    dlon = np.abs(np.gradient(lon)) if len(lon) > 1 else np.array([0.01])
    h = dlat * KM_PER_DEG
    w = dlon[None, :] * KM_PER_DEG * np.cos(np.radians(lat))[:, None]
    return h[:, None] * w


def parse_period(name: str) -> tuple[int | None, int | None]:
    """Find year and (optional) month in a file name:
    'vesseldensity_09_20200101.tif' -> (2020, 1), 'vd_2019_01.tif' -> (2019, 1), '2015.tif' -> (2015, None)."""
    m = re.search(r"(?<!\d)(20\d{2})(0[1-9]|1[0-2])([0-3]\d)(?!\d)", name)   # 20200101 (YYYYMMDD)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"(?<!\d)(20\d{2})[_-]?(0[1-9]|1[0-2])(?!\d)", name)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"(?<!\d)(20\d{2})(?!\d)", name)
    return (int(m.group(1)), None) if m else (None, None)
