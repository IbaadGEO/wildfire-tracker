"""Wildfire tracker: NASA FIRMS active-fire hotspots grouped into fires with DBSCAN."""
import argparse
import io
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import folium
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from matplotlib.colors import LinearSegmentedColormap, to_hex
from scipy.spatial import ConvexHull, QhullError
from sklearn.cluster import DBSCAN

EARTH_RADIUS_KM = 6371.0
PINK, INK = "#E8447A", "#3A1C2B"
API = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{source}/{area}/{days}"
# Public 7-day global files, used only when no MAP_KEY is set.
PUBLIC = {
    "VIIRS_SNPP_NRT": "suomi-npp-viirs-c2/csv/SUOMI_VIIRS_C2_Global_7d.csv",
    "VIIRS_NOAA20_NRT": "noaa-20-viirs-c2/csv/J1_VIIRS_C2_Global_7d.csv",
    "VIIRS_NOAA21_NRT": "noaa-21-viirs-c2/csv/J2_VIIRS_C2_Global_7d.csv",
    "MODIS_NRT": "modis-c6.1/csv/MODIS_C6_1_Global_7d.csv",
}


def read_csv_text(text):
    if not text.startswith("latitude"):
        raise ValueError(text.strip()[:200])  # FIRMS sends errors as plain text
    return pd.read_csv(io.StringIO(text))


def download(source, area, days):
    key = os.environ.get("FIRMS_MAP_KEY")
    if not key:
        print("FIRMS_MAP_KEY not set: using the public 7-day global file instead of the area API")
        url = "https://firms.modaps.eosdis.nasa.gov/data/active_fire/" + PUBLIC[source]
        df = read_csv_text(requests.get(url, timeout=300).text)
        w, s, e, n = map(float, area.split(","))
        df = df[df.longitude.between(w, e) & df.latitude.between(s, n)]
        first = (pd.to_datetime(df.acq_date).max() - pd.Timedelta(days=days - 1)).strftime("%Y-%m-%d")
        return df[df.acq_date >= first]
    try:
        return read_csv_text(requests.get(API.format(key=key, source=source, area=area, days=days), timeout=120).text)
    except ValueError as err:
        print(f"Day range rejected ({err}); fetching one day at a time")
    parts = []
    for i in range(days):
        day = (date.today() - timedelta(days=i)).isoformat()
        url = API.format(key=key, source=source, area=area, days=1) + "/" + day
        parts.append(read_csv_text(requests.get(url, timeout=120).text))
    return pd.concat(parts, ignore_index=True)


def load(source, area, days, refresh):
    cache = Path("data") / f"raw_{source}_{area.replace(',', '_')}_{days}d.csv"
    if refresh or not cache.exists():
        cache.parent.mkdir(exist_ok=True)
        download(source, area, days).to_csv(cache, index=False)
    raw = pd.read_csv(cache)
    # Area API uses l/n/h; the public files use low/nominal/high.
    df = raw[~raw.confidence.astype(str).str.lower().isin(["l", "low"])].copy()
    print(f"{len(raw)} detections in cache, {len(df)} left after dropping low confidence")
    return df


def cluster(df, eps_km=1.5, min_samples=3):
    coords = np.radians(df[["latitude", "longitude"]].to_numpy())
    return DBSCAN(eps=eps_km / EARTH_RADIUS_KM, min_samples=min_samples,
                  metric="haversine", algorithm="ball_tree").fit_predict(coords)


def to_km(lat, lon, lat0, lon0):
    """Local flat projection around (lat0, lon0); fine at single-fire scale."""
    x = np.radians(lon - lon0) * EARTH_RADIUS_KM * np.cos(np.radians(lat0))
    y = np.radians(lat - lat0) * EARTH_RADIUS_KM
    return np.column_stack([x, y])


def hull_area_km2(lat, lon):
    pts = to_km(lat, lon, lat.mean(), lon.mean())
    try:
        return ConvexHull(pts).volume  # in 2D, volume is the area
    except (QhullError, ValueError):  # fewer than 3 points, or all in a line
        return 0.0


def summarise(fires):
    rows = []
    for (fid, day), g in fires.groupby(["fire_id", "acq_date"]):
        rows.append({"fire_id": fid, "date": day, "hotspots": len(g), "total_frp_mw": round(g.frp.sum(), 1),
                     "center_lat": round(g.latitude.mean(), 5), "center_lon": round(g.longitude.mean(), 5),
                     "hull_area_km2": round(hull_area_km2(g.latitude.to_numpy(), g.longitude.to_numpy()), 2)})
    s = pd.DataFrame(rows).sort_values(["fire_id", "date"])
    # Spread direction: how far and which way the centre moved since the fire's previous day.
    prev = s.groupby("fire_id")[["center_lat", "center_lon"]].shift()
    d = to_km(s.center_lat.to_numpy(), s.center_lon.to_numpy(), prev.center_lat.to_numpy(), prev.center_lon.to_numpy())
    s["shift_km"] = np.round(np.hypot(d[:, 0], d[:, 1]), 2)
    s["shift_bearing_deg"] = np.round(np.degrees(np.arctan2(d[:, 0], d[:, 1])) % 360, 0)
    return s


def flag_static(summary, n_days):
    """Same spot every day with steady power: likely a gas flare or industrial site, not a wildfire."""
    g = summary.groupby("fire_id")
    stats = pd.DataFrame({"days": g.size(), "frp_cv": g.total_frp_mw.std() / g.total_frp_mw.mean(),
                          "max_shift": g.shift_km.max(), "area": g.hull_area_km2.max()})
    # FRP swings ~50% between passes with viewing angle, so position does most of the work here.
    return stats[(stats.days >= n_days) & (stats.frp_cv < 1) & (stats.max_shift < 1) & (stats.area < 2)].index


def make_map(df, totals, path):
    m = folium.Map()
    m.fit_bounds([[df.latitude.min(), df.longitude.min()], [df.latitude.max(), df.longitude.max()]])
    noise = df[df.fire_id == -1]
    for r in noise.itertuples():
        folium.CircleMarker([r.latitude, r.longitude], radius=2, color="#bbbbbb", fill=True, weight=0,
                            fill_opacity=0.7).add_to(m)
    days = sorted(df.acq_date.unique())  # colour means one thing: the day a hotspot was seen, pale to dark
    ramp = LinearSegmentedColormap.from_list("days", ["#F9B4CB", PINK, INK])
    colours = {d: to_hex(ramp(i / max(len(days) - 1, 1))) for i, d in enumerate(days)}
    for fid, g in df[df.fire_id >= 0].groupby("fire_id"):
        t = totals.loc[fid]
        popup = (f"<b>Fire {fid}</b>{' (possible static source)' if t.static else ''}<br>"
                 f"Days active: {t.days} ({t.first} to {t.last})<br>Hotspots: {t.hotspots}<br>"
                 f"Total FRP: {t.frp:,.0f} MW")
        for r in g.sort_values("acq_date").itertuples():
            folium.CircleMarker([r.latitude, r.longitude], radius=3, color=colours[r.acq_date], fill=True, weight=0,
                                fill_opacity=0.85, popup=folium.Popup(popup, max_width=260)).add_to(m)
    swatch = "<span style='display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:8px;background:{}'></span>{}<br>"
    keys = "".join(swatch.format(colours[d], f"{pd.Timestamp(d):%d %b}".lstrip("0")) for d in days)
    m.get_root().html.add_child(folium.Element(
        f"<div style='position:fixed;bottom:24px;left:12px;z-index:999;background:white;padding:12px 16px;"
        f"font:14px/1.7 system-ui,sans-serif;color:{INK};border-radius:6px'><b>Fires in northern Australia</b><br>"
        f"Colour shows the day a hotspot was seen<br>{keys}{swatch.format('#bbbbbb', 'Not grouped into a fire')}"
        f"Select a fire for its totals</div>"))
    m.get_root().header.add_child(folium.Element("<title>Five days of fires in northern Australia</title>"))
    m.save(path)


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK)
    ax.tick_params(colors=INK)


def make_chart(summary, totals, path):
    top = totals.sort_values("hotspots", ascending=False).head(5).index
    days = sorted(summary.date.unique())
    fig, axes = plt.subplots(1, len(top), figsize=(3 * len(top), 3), sharex=True, sharey=True)
    for ax, fid in zip(np.atleast_1d(axes), top):
        s = summary[summary.fire_id == fid].set_index("date").hotspots.reindex(days, fill_value=0)
        ax.plot(range(len(days)), s, color=PINK, marker="o", lw=2)
        ax.set_title(f"Fire {fid}\n{totals.loc[fid].hotspots} hotspots", color=INK, fontsize=10)
        ax.set_xticks(range(len(days)), [f"{pd.Timestamp(d):%d %b}" for d in days], rotation=45, fontsize=8)
        style(ax)
    np.atleast_1d(axes)[0].set_ylabel("Hotspots per day", color=INK)
    fig.suptitle("Five largest fires: hotspot count per day", color=INK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def make_overview(df, path):
    fig, ax = plt.subplots(figsize=(8, 5.5))
    n = df[df.fire_id == -1]
    f = df[df.fire_id >= 0]
    ax.scatter(n.longitude, n.latitude, s=2, color="#bbbbbb", label=f"Noise ({len(n)})")
    ax.scatter(f.longitude, f.latitude, s=2, c=f.fire_id % 20, cmap="tab20", label=f"In a fire ({len(f)}), coloured by fire")
    ax.set_xlabel("Longitude", color=INK)
    ax.set_ylabel("Latitude", color=INK)
    ax.set_aspect(1 / np.cos(np.radians(df.latitude.mean())))
    ax.set_title(f"{df.fire_id.max() + 1} fires found by DBSCAN", color=INK, fontweight="bold")
    ax.legend(loc="lower left", markerscale=5, frameon=False, labelcolor=INK)
    style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--area", default="129,-20,146,-10", help="west,south,east,north")
    p.add_argument("--days", type=int, default=5)
    p.add_argument("--source", default="VIIRS_NOAA20_NRT", choices=list(PUBLIC))
    p.add_argument("--eps-km", type=float, default=1.5)
    p.add_argument("--min-samples", type=int, default=3)
    p.add_argument("--refresh", action="store_true", help="ignore the cached CSV and download again")
    a = p.parse_args()

    df = load(a.source, a.area, a.days, a.refresh)
    if df.empty:
        sys.exit("No detections in this box. Pick a busier region on the FIRMS Fire Map.")
    df["fire_id"] = cluster(df, a.eps_km, a.min_samples)
    fires = df[df.fire_id >= 0]

    summary = summarise(fires)
    n_days = df.acq_date.nunique()
    static = flag_static(summary, n_days)
    summary["possible_static_source"] = summary.fire_id.isin(static)
    summary.to_csv("fires_summary.csv", index=False)

    g = fires.groupby("fire_id")
    totals = pd.DataFrame({"hotspots": g.size(), "frp": g.frp.sum(), "days": g.acq_date.nunique(),
                           "first": g.acq_date.min(), "last": g.acq_date.max()})
    totals["static"] = totals.index.isin(static)
    make_map(df, totals, "fires_map.html")
    make_chart(summary, totals, "top5_fires.png")
    make_overview(df, "fires_overview.png")

    print(f"{len(df)} hotspots over {n_days} days ({df.acq_date.min()} to {df.acq_date.max()})")
    print(f"{len(totals)} fires, {len(fires)} hotspots in fires, {(df.fire_id == -1).sum()} noise")
    print(f"Possible static sources: {list(static)}")
    print("Largest fires:")
    print(totals.sort_values("hotspots", ascending=False).head(5).to_string())


if __name__ == "__main__":
    main()
