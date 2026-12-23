"""Daily counts behind the 2024 calendar in viewer.html -> docs/days_2024.json. Run from the repository root after model.py."""
import json
from pathlib import Path

import pandas as pd

threshold = json.loads(Path("results/metrics.json").read_text())["threshold_km2"]
t = pd.read_csv("data/events_2024.csv", parse_dates=["day1"], usecols=["country", "day1", "footprint_km2"])
t["large"] = t.footprint_km2 >= threshold
days = pd.date_range("2024-01-01", "2024-12-31")
out = {}
for country, g in [("All four", t)] + [(c.replace("_", " "), g) for c, g in t.groupby("country")]:
    by_day = g.groupby(g.day1.dt.normalize()).large.agg(["size", "sum"]).reindex(days, fill_value=0)
    out[country] = {"fires": by_day["size"].tolist(), "large": by_day["sum"].tolist()}
assert sum(out["All four"]["large"]) == sum(sum(v["large"]) for k, v in out.items() if k != "All four")
Path("docs/days_2024.json").write_text(json.dumps({"threshold_km2": threshold, "places": out}, separators=(",", ":")))
print({k: (sum(v["fires"]), sum(v["large"]), max(v["large"])) for k, v in out.items()})
