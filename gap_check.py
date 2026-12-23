"""How much do the 19 days with no satellite data in 2024 change the test scores? Uses the saved model; nothing is retrained.

A fire still burning across a gap is counted as a new fire when detections return, and a fire first seen just before
a gap may be cut short. Two tests: leave those fires out, and re-track 2024 with each gap closed up so they rejoin.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from events import COUNTRIES, LINK_DAYS, clean, event_table, load_year, track
from model import events_with_weather, scores
from weather import WEATHER

YEAR = 2024
KEY = ["country", "day1", "lat", "lon"]


def empty_days(dates_by_country, year=YEAR):
    """Days on which no country has a single detection."""
    every = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    return every.difference(pd.DatetimeIndex(sorted(set().union(*dates_by_country))))


def close_gaps(dates, gaps):
    """Shift each date back by the number of empty days before it, so the days either side of a gap are neighbours."""
    return dates - pd.to_timedelta(np.searchsorted(gaps, dates), unit="D")


def near_gap(table, gaps):
    """(first seen within LINK_DAYS after an empty day, last seen within LINK_DAYS before one)."""
    after = {g + pd.Timedelta(days=k) for g in gaps for k in range(1, LINK_DAYS + 1)}
    before = {g - pd.Timedelta(days=k) for g in gaps for k in range(1, LINK_DAYS + 1)}
    return table.day1.isin(after).to_numpy(), table.last_day.isin(before).to_numpy()


def dates_in(country):
    return set(pd.to_datetime(load_year(country, YEAR).acq_date.unique()))


def retrack(country, gaps):
    df = clean(load_year(country, YEAR))
    df["seen"] = df.acq_date
    df["acq_date"] = close_gaps(pd.to_datetime(df.acq_date), gaps).dt.strftime("%Y-%m-%d")
    df = track(df)
    df["acq_date"] = df.seen
    return event_table(df, YEAR, country)


def score_table(t, bundle):
    y = (t.footprint_km2 >= bundle["threshold_km2"]).to_numpy()
    return {"size_rule": scores((y, t.n_hot.to_numpy())),
            "gradient_boosting": scores((y, bundle["model"].predict_proba(t[bundle["columns"]])[:, 1]))}


def main():
    bundle = joblib.load("results/model.joblib")
    t = events_with_weather(YEAR)
    with ProcessPoolExecutor(len(COUNTRIES)) as pool:
        gaps = empty_days(list(pool.map(dates_in, COUNTRIES)))
        joined = pd.concat(pool.map(retrack, COUNTRIES, [gaps] * len(COUNTRIES)), ignore_index=True)

    late, cut = near_gap(t, gaps)
    large = (t.footprint_km2 >= bundle["threshold_km2"]).to_numpy()
    # Rejoined fires keep their real first day, so nearly all already have weather; the model accepts blanks for the rest.
    rounded = [x.assign(lat=x.lat.round(5), lon=x.lon.round(5)) for x in (joined, t)]
    joined = rounded[0].merge(rounded[1][KEY + WEATHER].drop_duplicates(KEY), on=KEY, how="left")

    out = {"empty_days": [f"{d:%Y-%m-%d}" for d in gaps],
           "first_seen_just_after": {"fires": int(late.sum()), "large": int(large[late].sum())},
           "last_seen_just_before": {"fires": int(cut.sum()), "large": int(large[cut].sum())},
           "as_published": score_table(t, bundle),
           "without_first_seen_after": score_table(t[~late], bundle),
           "without_either": score_table(t[~late & ~cut], bundle),
           "gaps_closed": score_table(joined, bundle),
           "gaps_closed_without_weather": int(joined[WEATHER].isna().any(axis=1).sum())}
    Path("results/gap_check.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
