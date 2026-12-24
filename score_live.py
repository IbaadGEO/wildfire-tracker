"""Score this week's new fires with the trained model and map them by risk."""
import json
import time
from datetime import datetime, timezone

import folium
import joblib
import numpy as np
import pandas as pd
import requests

from events import new_events, track, features
from weather import WEATHER, cell
from wildfires import INK, PINK, PUBLIC, read_csv_text

# Boxes around the four training countries (west, south, east, north). They clip in some neighbours.
BOXES = {"Australia": (112, -44, 154, -10), "United States and Canada": (-170, 24, -52, 72),
         "Brazil": (-74, -34, -34, 6)}
METEO = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=temperature_2m_max,"
         "relative_humidity_2m_mean,wind_speed_10m_max,precipitation_sum&past_days=40&forecast_days=1"
         "&wind_speed_unit=ms&timezone=GMT")


def get(url, timeout=120, waits=(0, 30, 60, 120)):
    """Fetch a URL, retrying timeouts, dropped connections, rate limits (429) and server errors."""
    for i, wait in enumerate(waits, 1):
        time.sleep(wait)
        try:
            r = requests.get(url, timeout=timeout)
            if r.status_code == 429 or r.status_code >= 500:
                r.raise_for_status()
            break
        except requests.RequestException as err:
            print(f"Attempt {i} of {len(waits)} failed: {type(err).__name__}", flush=True)
            if i == len(waits):
                raise
    r.raise_for_status()
    return r


def week():
    """S-NPP to match training; fall back to NOAA-20 (same VIIRS sensor, other overpass times) if empty."""
    for source in ("VIIRS_SNPP_NRT", "VIIRS_NOAA20_NRT"):
        url = "https://firms.modaps.eosdis.nasa.gov/data/active_fire/" + PUBLIC[source]
        df = read_csv_text(get(url).text)
        if len(df):
            return source, df
        print(f"{source} file is empty, trying the next sensor")
    raise SystemExit("No near-real-time VIIRS data available")


def weather(events):
    cells = events.assign(clat=cell(events.lat), clon=cell(events.lon))[["clat", "clon"]].drop_duplicates()
    tables = {}
    for i in range(0, len(cells), 20):
        chunk = cells.iloc[i:i + 20]
        url = METEO.format(lat=",".join(map(str, chunk.clat)), lon=",".join(map(str, chunk.clon)))
        data = get(url).json()
        for (la, lo), d in zip(chunk.itertuples(index=False), data if isinstance(data, list) else [data]):
            t = pd.DataFrame(d["daily"]).set_index("time")
            t.index = pd.to_datetime(t.index)
            t.columns = ["tmax", "rh", "wind_max", "precip"]
            t["precip30"] = t.precip.shift(1).rolling(30, min_periods=20).sum()
            tables[(la, lo)] = t
    rows = []
    for e in events.itertuples():
        t = tables[(cell(e.lat), cell(e.lon))]
        d = pd.Timestamp(e.day1).normalize()
        rows.append(t.loc[d, WEATHER] if d in t.index else pd.Series(index=WEATHER, dtype=float))
    return pd.concat([events, pd.DataFrame(rows, index=events.index)], axis=1)


def risk_map(scored, old, source, cut, path, window):
    # one copy of the world, opened on the study boxes instead of the whole globe
    m = folium.Map(tiles=None, zoom_snap=0.25, min_zoom=0.75)
    folium.TileLayer("OpenStreetMap", no_wrap=True, min_zoom=0).add_to(m)
    w, s, e_, n = zip(*BOXES.values())
    m.fit_bounds([[max(min(s), -45), max(min(w), -140)], [min(max(n), 62), max(e_)]])
    # Leaflet adds overlapping tile edges together, which draws white lines between tiles at fractional zooms
    m.get_root().header.add_child(folium.Element(
        "<title>Wildfire tracker: live map</title><style>.folium-map.leaflet-container{background:#aad3df}"
        ".leaflet-container img.leaflet-tile{width:257px!important;height:257px!important;mix-blend-mode:normal!important}</style>"))
    for e in old.itertuples():
        folium.CircleMarker([e.lat, e.lon], radius=2, color="#bbbbbb", weight=0, fill=True, fill_opacity=0.6,
                            tooltip="Burning before the start date, not scored").add_to(m)
    for e in scored.sort_values("risk").itertuples():
        high = e.risk >= cut
        folium.CircleMarker(
            [e.lat, e.lon], radius=7 if high else 4, color=PINK if high else INK, weight=0, fill=True,
            fill_opacity=0.9 if high else 0.6,
            popup=folium.Popup(f"<b>{'Score in the top 10% of 2024' if high else 'Score below the top 10% of 2024'}</b><br>"
                               f"First seen {e.day1:%d %b}<br>Hotspots on day 1: {e.n_hot}<br>"
                               f"Radiative power on day 1: {e.frp_sum:,.0f} MW<br>Model score: {e.risk:.2f}", max_width=240),
        ).add_to(m)
    dot = "<span style='display:inline-block;width:{0}px;height:{0}px;border-radius:50%;background:{1};margin:0 8px 0 {2}px'></span>{3}<br>"
    note = (f"<div style='position:fixed;bottom:24px;left:12px;z-index:999;background:white;padding:12px 16px;"
            f"font:14px/1.7 system-ui,sans-serif;color:{INK};border-radius:6px'><b>New fires, {window}</b><br>"
            + dot.format(14, PINK, 0, "Score in the top 10% of 2024") + dot.format(8, INK, 3, "Score below the top 10% of 2024")
            + dot.format(6, "#bbb", 4, "Burning before the start date, not scored")
            + f"Sensor: {source.replace('_', ' ')}. Updated daily.</div>")
    m.get_root().html.add_child(folium.Element(note))
    m.save(path)


def main():
    bundle = joblib.load("results/model.joblib")
    source, df = week()
    df = df[~df.confidence.astype(str).str.lower().isin(["l", "low"])]
    inside = np.zeros(len(df), bool)
    for w, s, e, n in BOXES.values():
        inside |= df.longitude.between(w, e).to_numpy() & df.latitude.between(s, n).to_numpy()
    df = df[inside]
    start = df.acq_date.min()
    table = features(track(df))
    scored = new_events(table, start).copy()
    old = table[~table.index.isin(scored.index)]
    scored = weather(scored)
    scored["risk"] = bundle["model"].predict_proba(scored[bundle["columns"]])[:, 1]
    window = f"{pd.Timestamp(start):%d %b} to {pd.Timestamp(df.acq_date.max()):%d %b %Y}"
    risk_map(scored, old, source, bundle["alert_cut"], "risk_map.html", window)
    summary = {"made": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "sensor": source,
               "window": f"{start} to {df.acq_date.max()}", "detections": len(df), "events": len(table),
               "scored": len(scored), "top_band": int((scored.risk >= bundle["alert_cut"]).sum())}
    print(json.dumps(summary, indent=2))
    with open("results/live.json", "w") as f:
        json.dump(summary, f, indent=2)


if __name__ == "__main__":
    main()
