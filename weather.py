"""Day-one weather for each fire event from NASA POWER, one request per 0.5 degree cell, cached."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

POWER = ("https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M_MAX,RH2M,WS10M_MAX,PRECTOTCORR"
         "&community=AG&longitude={lon}&latitude={lat}&start=20221201&end=20241231&format=JSON")
NAMES = {"T2M_MAX": "tmax", "RH2M": "rh", "WS10M_MAX": "wind_max", "PRECTOTCORR": "precip"}
WEATHER = list(NAMES.values()) + ["precip30"]
CACHE = Path("data/power")


def cell(x):
    return np.floor(np.asarray(x) / 0.5) * 0.5 + 0.25


def parse(payload):
    """POWER JSON to a daily table; -999 is POWER's fill value for missing data."""
    p = payload["properties"]["parameter"]
    df = pd.DataFrame({NAMES[k]: pd.Series(v) for k, v in p.items()}).replace(-999.0, np.nan)
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df["precip30"] = df.precip.shift(1).rolling(30, min_periods=20).sum()  # the 30 days before, not including
    return df


def fetch(lat, lon):
    path = CACHE / f"{lat:.2f}_{lon:.2f}.json"
    if not path.exists():
        r = None
        for wait in (0, 10, 30, 90):
            time.sleep(wait)
            try:
                r = requests.get(POWER.format(lat=lat, lon=lon), timeout=120)
                if r.ok:
                    break
            except requests.RequestException:
                continue
        if r is None:
            raise requests.ConnectionError(f"no response from POWER for {lat}, {lon}")
        r.raise_for_status()
        tmp = path.with_suffix(".part")
        tmp.write_text(r.text)
        tmp.replace(path)  # never leave a half-written file in the cache
    return parse(json.loads(path.read_text()))


def add_weather(events, workers=8):
    CACHE.mkdir(parents=True, exist_ok=True)
    events = events.assign(clat=cell(events.lat), clon=cell(events.lon))
    cells = events[["clat", "clon"]].drop_duplicates().itertuples(index=False)
    def get(c):
        try:
            return c, fetch(c.clat, c.clon)
        except (requests.RequestException, KeyError, ValueError) as err:
            print(f"weather failed for {c}: {err}")
            return c, None
    with ThreadPoolExecutor(workers) as pool:
        tables = dict(pool.map(get, list(cells)))
    rows = []
    for e in events.itertuples():
        t = tables.get((e.clat, e.clon))
        d = pd.Timestamp(e.day1).normalize()
        rows.append(t.loc[d, WEATHER] if t is not None and d in t.index else pd.Series(index=WEATHER, dtype=float))
    w = pd.DataFrame(rows, index=events.index)
    return pd.concat([events.drop(columns=["clat", "clon"]), w], axis=1)
