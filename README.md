# Wildfire tracker from space

![Fires 60 and 63 near Forsayth, Queensland, on the interactive map](map_screenshot.jpg)

Satellite fire detections from NASA FIRMS, grouped into individual fires with DBSCAN and tracked day by day. The run below covers northern Australia (Top End, Gulf Country and Cape York) from the 15th to the 19th of December 2026.

**[Open the live map](https://ibaadgeo.github.io/wildfire-tracker/fires_map.html)**

Outputs: [fires_map.html](fires_map.html) (interactive map), [fires_summary.csv](fires_summary.csv) (one row per fire per day), [top5_fires.png](top5_fires.png) and [fires_overview.png](fires_overview.png).

## How it works

A satellite passes over and its VIIRS sensor marks every 375 m pixel that is much hotter than the ground around it. NASA FIRMS puts each of those pixels in a table as one row, with its position, date, time, a confidence level and its fire radiative power (FRP, in megawatts). FRP is a rough measure of how hard that spot is burning.

The problem is that one big fire covers hundreds of pixels. The table gives me hundreds of separate dots and no label saying which dots are the same fire.

I used DBSCAN to group them. It works on distance. If a dot has at least `min_samples` dots within `eps` of it (itself included), it starts or joins a cluster, and the cluster keeps growing through any dot that passes the same test. A dot that never gets pulled into a cluster is labelled `-1`, which means noise. I treat each cluster as one fire.

```python
coords = np.radians(df[["latitude", "longitude"]])
labels = DBSCAN(eps=1.5 / 6371, min_samples=3, metric="haversine").fit_predict(coords)
```

Haversine distance is the distance along the curve of the Earth. Scikit-learn works it out on a sphere of radius 1, so the coordinates have to go in as radians and the answer comes out in radians. That means `eps` has to be in radians too. I divide 1.5 km by the Earth's radius (6,371 km) to get it. If I left `eps` as 1.5, that would mean 1.5 radians, about 9,500 km, and every hotspot on the planet would end up in one cluster. `test_wildfires.py` checks this: two groups of dots 10 km apart must stay as two fires, and a lone dot must come out as noise.

I cluster all five days in one go, so a fire keeps the same ID while it grows. Then for each fire on each day I work out how many hotspots it had, its total FRP, its centre point and a rough area. The area is the convex hull of that day's dots in km² (the smallest shape with no inward bends that fits round them all). I also record how far the centre moved since the previous day and in which direction, which shows the way the fire is spreading.

### Parameters

`eps = 1.5 km`. Neighbouring VIIRS pixels are about 375 m apart, and up to about 800 m apart near the edge of the satellite's view. A gap of 1.5 km still links pixels along the same fire front if a few pixels between them are unburnt or under cloud. It is also short enough that two fires a few kilometres apart stay separate. On the map the clusters are compact patches, with no long chains running across the region.

`min_samples = 3`. One or two hot pixels on their own are often something small, such as a burning pile or a false detection. Three is the smallest group I count as a fire.

Before clustering I drop low-confidence detections (`l` in the area API, `low` in the global files).

## Results

| | |
|---|---|
| Detections downloaded | 10,717 |
| After dropping low confidence | 10,058 |
| Fires found | 309 |
| Hotspots inside a fire | 9,747 |
| Noise | 311 |
| Possible static sources | 0 |

![Hotspot count per day for the five largest fires](top5_fires.png)

The largest fire (ID 60, about 30 km southeast of Forsayth, Queensland) had 613 hotspots over four days. Its hull area grew from 7 km² on the 15th to 90 km² on the 18th, and its centre moved about 8 km west-southwest (bearings 233 to 283°). Fire 63 next to it had the highest total power, 3,656 MW summed over all its hotspots, and reached 146 km², the largest single-day hull in the run.

Most fires are short. 122 of the 309 appear on one day only, and only 8 burned on all five days.

Every fire drops sharply on the 19th of December. This is the download, not the fires: the 19th had only 233 detections because the day was still in progress when the file was downloaded.

The convex hull overestimates the area of fires with ragged edges or two arms, and underestimates by up to one pixel width around the rim. Treat it as a rough size.

### Checking for fires that are not wildfires

Gas flares, steelworks and volcanoes show up as hotspots too. They sit in exactly the same place every day. The script flags a cluster as a possible static source if it appears on every day of the run, its centre never moves more than 1 km between days, its hull stays under 2 km² and its daily FRP doesn't vary much (coefficient of variation under 1).

In northern Australia nothing was flagged. The 8 fires that burned all five days all moved or spread. To check the flag works, I ran the same code on southern Iraq's oil fields (`--area 46,29.5,49,31.5`). It flagged 12 of 59 clusters, including several near 30.5° N, 47.3° E in the Rumaila field area. Those sites moved less than 0.35 km in five days.

One thing that run showed: FRP at a fixed flare varied by about 50% between days, because the satellite sees it from a different angle on each pass. My first version required variation under 0.5 and missed the three biggest flares at 0.52. Position turned out to be the reliable test, so the FRP limit is now loose.

### Cross-check

I opened the FIRMS Fire Map at the same place and dates (143.86° E, 18.82° S, 15th to 19th of December). The two big detection patches and the small spots around them match fires 60 and 63 on my map.

## Data notes

The project brief uses `VIIRS_SNPP_NRT` (Suomi NPP). For the week of this run that feed was empty: the area API and the public global files returned only a header row. NOAA-20 carries the same VIIRS instrument, so it is the default here (`--source` switches between NOAA-20, NOAA-21, S-NPP and MODIS).

California (the brief's example box) had only 617 usable detections in December. Northern Australia was in its late dry season burn with ten times as many.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export FIRMS_MAP_KEY="your-key"    # free from https://firms.modaps.eosdis.nasa.gov/api/map_key/
python wildfires.py --area 129,-20,146,-10 --days 5
python test_wildfires.py
```

The key is read only from the environment and never written to a file. With a key the script calls the FIRMS area API, and if the API rejects the day range it fetches one day at a time. Without a key it downloads the public 7-day global file and cuts out the box. The raw CSV is cached in `data/`; add `--refresh` to download again.

## Credits and data

NASA FIRMS, Fire Information for Resource Management System: https://firms.modaps.eosdis.nasa.gov/. NRT VIIRS 375 m Active Fire product VJ114IMGTDL_NRT, distributed from NASA FIRMS, doi:10.5067/FIRMS/VIIRS/VJ114IMGT_NRT.002.

Schroeder, W., Oliva, P., Giglio, L. and Csiszar, I. A. (2014). The new VIIRS 375 m active fire detection data product: algorithm description and initial assessment. *Remote Sensing of Environment*, 143, 85 to 96.

Map tiles © OpenStreetMap contributors.

For learning only. This is not an emergency alert tool.
