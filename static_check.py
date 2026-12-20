"""Test the tracker's static-source rule against NASA's own `type` labels, in 5-day windows over 2024."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from events import COUNTRIES, load_year
from wildfires import cluster, flag_static, summarise

WINDOW = 5


def flag_year(df):
    """True for detections in a cluster the rule flags, running the tracker on consecutive 5-day windows."""
    day = pd.to_datetime(df.acq_date)
    k = ((day - day.min()).dt.days // WINDOW).to_numpy()
    flagged = np.zeros(len(df), bool)
    for w in np.unique(k):
        idx = np.flatnonzero(k == w)
        win = df.iloc[idx].copy()
        win["fire_id"] = cluster(win)
        fires = win[win.fire_id >= 0]
        if fires.empty:
            continue
        static = flag_static(summarise(fires), win.acq_date.nunique())
        flagged[idx] = win.fire_id.isin(static).to_numpy()
    return flagged


def main():
    cache = Path("data/static_flags_2024.csv")
    parts = [pd.read_csv(cache)] if cache.exists() else []
    for c in [] if parts else COUNTRIES:
        df = load_year(c, 2024)
        df = df[~df.confidence.astype(str).str.lower().isin(["l", "low"])].reset_index(drop=True)
        df["flagged"] = flag_year(df)
        df["country"] = c
        parts.append(df[["latitude", "longitude", "type", "flagged", "country"]])
        print(f"{c}: {len(df)} detections, {df.flagged.sum()} flagged, {(df.type == 2).sum()} labelled static")
    d = pd.concat(parts, ignore_index=True)
    d.to_csv(cache, index=False)
    truth = d.type == 2
    tp = (d.flagged & truth).sum()
    out = {"detections": len(d), "flagged": int(d.flagged.sum()), "labelled_static": int(truth.sum()),
           "precision": round(float(tp / d.flagged.sum()), 3), "recall": round(float(tp / truth.sum()), 3),
           "flagged_but_offshore_type3": int((d.flagged & (d.type == 3)).sum()),
           "flagged_but_vegetation_type0": int((d.flagged & (d.type == 0)).sum())}
    d["place"] = (d.latitude.round(0).astype(int).astype(str) + ", " + d.longitude.round(0).astype(int).astype(str))
    d["spot"] = d.country + " near " + d.place
    out["top_missed_places"] = {k: int(v) for k, v in d[truth & ~d.flagged].spot.value_counts().head(5).items()}
    out["top_false_alarm_places"] = {k: int(v) for k, v in d[~truth & d.flagged].spot.value_counts().head(5).items()}
    Path("results").mkdir(exist_ok=True)
    Path("results/static_check.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
