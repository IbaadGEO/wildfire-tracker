"""Turn a year of FIRMS detections into linked fire events with day-one features and labels."""
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.neighbors import BallTree

from wildfires import EARTH_RADIUS_KM, cluster, hull_area_km2, to_km

COUNTRIES = ["Australia", "United_States", "Canada", "Brazil"]
YEARLY = "https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/{year}/viirs-snpp_{year}_{country}.csv"
CELL_KM = 0.375
LINK_KM = 1.5
LINK_DAYS = 2  # a fire may skip one day (cloud, missed pass) and still be the same event
FEATURES = ["n_hot", "frp_sum", "frp_max", "frp_mean", "hull_km2", "n_passes", "night_share",
            "bt4_max", "abs_lat", "month"]


def load_year(country, year):
    path = Path("data/country") / f"viirs-snpp_{year}_{country}.csv"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(YEARLY.format(year=year, country=country), timeout=600)
        r.raise_for_status()
        path.write_bytes(r.content)
    return pd.read_csv(path)


def clean(df):
    """Vegetation fires only (type 0), without low-confidence detections."""
    low = df.confidence.astype(str).str.lower().isin(["l", "low"])
    return df[(df["type"] == 0) & ~low].copy()


def track(df, eps_km=1.5, min_samples=3):
    """Cluster each day, then join clusters that touch within LINK_KM and LINK_DAYS. Adds `event` (-1 = noise)."""
    df = df.sort_values("acq_date").reset_index(drop=True)
    day = pd.to_datetime(df.acq_date).to_numpy().astype("datetime64[D]").astype(int)
    cid = np.full(len(df), -1)
    n = 0
    for d in np.unique(day):
        idx = np.flatnonzero(day == d)
        if len(idx) < min_samples:
            continue
        lab = cluster(df.iloc[idx], eps_km, min_samples)
        keep = lab >= 0
        cid[idx[keep]] = lab[keep] + n
        n += lab.max() + 1 if keep.any() else 0
    df["event"] = -1
    if n == 0:
        return df

    rad = np.radians(df[["latitude", "longitude"]].to_numpy())
    src, dst = [], []
    for d in np.unique(day[cid >= 0]):
        now = np.flatnonzero((day == d) & (cid >= 0))
        before = np.flatnonzero((day >= d - LINK_DAYS) & (day < d) & (cid >= 0))
        if len(before) == 0:
            continue
        hits = BallTree(rad[before], metric="haversine").query_radius(rad[now], LINK_KM / EARTH_RADIUS_KM)
        for i, h in zip(now, hits):
            if len(h):
                src.append(np.full(len(h), cid[i]))
                dst.append(cid[before[h]])
    if src:
        s, t = np.concatenate(src), np.concatenate(dst)
        graph = coo_matrix((np.ones(len(s)), (s, t)), shape=(n, n))
    else:
        graph = coo_matrix((n, n))
    _, comp = connected_components(graph, directed=False)
    df.loc[cid >= 0, "event"] = comp[cid[cid >= 0]]
    return df


def footprint_km2(lat, lon):
    """Distinct 375 m cells touched by the hotspots, times the cell area."""
    xy = np.floor(to_km(lat, lon, lat.mean(), lon.mean()) / CELL_KM).astype(np.int64)
    return len(np.unique(xy, axis=0)) * CELL_KM ** 2


def n_passes(acq_time):
    """Overpasses on one day: detection times more than 30 minutes apart start a new pass."""
    t = np.sort(np.unique(acq_time // 100 * 60 + acq_time % 100))
    return 1 + int((np.diff(t) > 30).sum())


def event_table(df, year, country=""):
    """One row per event with day-one features and whole-life labels. Drops events cut off by the year's edges."""
    t = features(df, year, country)
    if t.empty:
        return t
    start, end = pd.Timestamp(f"{year}-01-03"), pd.Timestamp(f"{year}-12-17")
    return t[(t.day1 >= start) & (t.day1 <= end)].reset_index(drop=True)


def features(df, year="", country=""):
    rows = []
    for eid, g in df[df.event >= 0].groupby("event"):
        days = pd.to_datetime(g.acq_date)
        day1 = days.min()
        d1 = g[days == day1]
        lat, lon = d1.latitude.to_numpy(), d1.longitude.to_numpy()
        rows.append({
            "event_id": f"{country}-{year}-{eid}", "country": country, "year": year, "day1": day1,
            "lat": lat.mean(), "lon": lon.mean(), "n_hot": len(d1), "frp_sum": d1.frp.sum(),
            "frp_max": d1.frp.max(), "frp_mean": d1.frp.mean(), "hull_km2": hull_area_km2(lat, lon),
            "n_passes": n_passes(d1.acq_time.to_numpy()), "night_share": (d1.daynight == "N").mean(),
            "bt4_max": d1.bright_ti4.max(), "abs_lat": abs(lat.mean()), "month": day1.month,
            "footprint_km2": footprint_km2(g.latitude.to_numpy(), g.longitude.to_numpy()),
            "days_active": days.dt.normalize().nunique(), "last_day": days.max(),
        })
    return pd.DataFrame(rows)


def new_events(table, window_start):
    """Live scoring: only events first seen after the window's first day have a known day one."""
    return table[table.day1 > pd.Timestamp(window_start)]


def build(year):
    out = Path("data") / f"events_{year}.csv"
    if out.exists():
        return pd.read_csv(out, parse_dates=["day1", "last_day"])
    parts = []
    for c in COUNTRIES:
        df = track(clean(load_year(c, year)))
        t = event_table(df, year, c)
        print(f"{c} {year}: {len(df)} detections, {(df.event >= 0).sum()} in events, {len(t)} events kept")
        parts.append(t)
    t = pd.concat(parts, ignore_index=True)
    t.to_csv(out, index=False)
    return t


if __name__ == "__main__":
    for y in (2023, 2024):
        build(y)
