"""Checks for event tracking. Run: python test_events.py"""
import numpy as np
import pandas as pd

from events import CELL_KM, event_table, footprint_km2, n_passes, new_events, track
from gap_check import close_gaps, empty_days, near_gap


def blob(lat, lon, day, n=4):
    d = 0.003  # about 330 m
    return pd.DataFrame({"latitude": lat + d * np.arange(n) % (2 * d), "longitude": lon + d * (np.arange(n) // 2),
                         "acq_date": day, "acq_time": 300, "frp": 10.0, "daynight": "D", "bright_ti4": 330.0})


def test_link_gap():
    df = track(pd.concat([blob(-15, 135, "2023-06-01"), blob(-15, 135, "2023-06-03"),
                          blob(-15, 140, "2023-06-01"), blob(-15, 140, "2023-06-05")]))
    a = df[df.longitude < 137].event.unique()
    b = df[df.longitude > 137].groupby("acq_date").event.first()
    assert len(a) == 1 and a[0] >= 0, "a one-day gap should stay one event"
    assert b.nunique() == 2, "a three-day gap should split into two events"


def test_empty_day():
    df = track(blob(-15, 135, "2023-06-01", n=2))
    assert (df.event == -1).all()


def test_footprint():
    lat = np.array([0.0001, 0.0002, 0.0003, 0.0004, 1.0])
    lon = np.array([0.0001, 0.0002, 0.0003, 0.0004, 1.0])
    assert footprint_km2(lat, lon) == 2 * CELL_KM ** 2


def test_footprint_latitude():
    """A filled 6 km square has the same area at the equator and at 60 degrees north or south."""
    step = np.arange(0.05, 6, 0.1) / 111.195
    for lat0 in (0, 60, -60):
        lat, lon = np.meshgrid(lat0 + step, 20 + step / np.cos(np.radians(lat0)))
        assert abs(footprint_km2(lat.ravel(), lon.ravel()) / 36 - 1) < 0.15, lat0


def test_passes():
    assert n_passes(np.array([1530, 1531, 1545, 1730])) == 2


def test_edges_and_live():
    df = track(pd.concat([blob(-15, 135, "2023-12-20"), blob(-15, 136, "2023-06-01")]))
    t = event_table(df, 2023)
    assert len(t) == 1 and t.day1.iloc[0] == pd.Timestamp("2023-06-01"), "late-December events are cut"
    assert len(new_events(t, "2023-06-01")) == 0, "fires burning on the window's first day are not scored"
    assert len(new_events(t, "2023-05-30")) == 1


def test_satellite_gap():
    days = [set(pd.to_datetime(["2023-06-01", "2023-06-06"])), set(pd.to_datetime(["2023-06-02"]))]
    gaps = empty_days(days, 2023)
    gaps = gaps[(gaps > "2023-06-01") & (gaps < "2023-06-07")]
    assert [d.day for d in gaps] == [3, 4, 5], "a day counts as empty only if every country is empty"
    shifted = close_gaps(pd.Series(pd.to_datetime(["2023-06-02", "2023-06-06", "2023-06-07"])), gaps)
    assert shifted.dt.day.tolist() == [2, 3, 4], "the days either side of a gap become neighbours"
    t = pd.DataFrame({"day1": pd.to_datetime(["2023-06-01", "2023-06-07", "2023-06-08"]),
                      "last_day": pd.to_datetime(["2023-06-02", "2023-06-07", "2023-06-08"])})
    late, cut = near_gap(t, gaps)
    assert late.tolist() == [False, True, False] and cut.tolist() == [True, False, False]


if __name__ == "__main__":
    for f in [test_link_gap, test_empty_day, test_footprint, test_footprint_latitude, test_passes, test_edges_and_live, test_satellite_gap]:
        f()
    print("all checks passed")
