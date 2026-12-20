"""Checks that eps really means 1.5 km on the ground. Run: python test_wildfires.py"""
import numpy as np
import pandas as pd

from wildfires import cluster, hull_area_km2

KM_PER_DEG_LAT = 6371 * np.pi / 180


def blob(lat, lon, n=4, spacing_km=0.5):
    return [(lat + i * spacing_km / KM_PER_DEG_LAT, lon) for i in range(n)]


# Two tight blobs 10 km apart, plus one isolated dot 50 km away.
pts = blob(-15, 135) + blob(-15 + 10 / KM_PER_DEG_LAT, 135) + [(-15 + 50 / KM_PER_DEG_LAT, 135)]
labels = cluster(pd.DataFrame(pts, columns=["latitude", "longitude"]))
assert len(set(labels[:4])) == 1 and labels[0] >= 0, labels
assert labels[4] >= 0 and labels[4] != labels[0], labels
assert labels[-1] == -1, "an isolated dot must be noise"

# A 1 km x 1 km square has area 1 km2.
d = 1 / KM_PER_DEG_LAT
lat = np.array([0, 0, d, d])
lon = np.array([0, d, d, 0])
assert abs(hull_area_km2(lat, lon) - 1) < 0.01
assert hull_area_km2(lat[:2], lon[:2]) == 0
print("all checks passed")
