<div align="center">

# Wildfire Tracker from Space

**Which new fires will grow large? A model that ranks fires on their first day, trained on 2023 and tested on 2024 satellite data**

[![Live map](https://img.shields.io/badge/live_map-ibaadgeo.github.io-E8447A?style=flat-square)](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html) ![Data: public and cited](https://img.shields.io/badge/data-public_%26_cited-2f9e44?style=flat-square) [![Code: MIT](https://img.shields.io/badge/code-MIT-868e96?style=flat-square)](LICENSE)

<a href="https://ibaadgeo.github.io/wildfire-tracker/risk_map.html"><img src="docs/media/map_tour.webp" width="820" alt="Animation of the live risk map. It opens on the world view of new fires in the United States, Brazil and Australia, pans to Australia and zooms into northern Queensland. A cursor clicks the top-scored fire and its details open: first seen 16 Dec, 82 hotspots on day one, 523 MW of fire radiative power, model score 1.00. The map then zooms back out."></a>

<sub>New fires from the 13th to the 19th of December 2026, coloured by the model's risk score. The live map is rescored every morning by a GitHub Action. Basemap © OpenStreetMap contributors.</sub>

| **284,313** | **64%** | **10&nbsp;km²** | **4** |
|:---:|:---:|:---:|:---:|
| fire events tracked | of large fires caught in the top 10% | "large fire" threshold | countries |

**[Open the live map](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html)** · [What it does](#what-it-does) · [Results](#results) · [Method](#method-at-a-glance) · [Sources](#references)

<sub>By [Ibaad Sidik](https://github.com/IbaadGEO)</sub>

</div>

A satellite spots thousands of new fires every day, and nearly all of them burn out small. A few become large. This project asks whether you can tell which ones from what the satellite sees on the fire's first day. I tracked every fire NASA's VIIRS sensor recorded in Australia, the United States, Canada and Brazil over two years, labelled each one by how big it eventually got, and trained a model to rank new fires by risk.

On 2024, a year the model never trained on, its riskiest 10% of new fires held 64% of the fires that went on to burn more than 10 km². Ranking by size on day one alone catches 58%.

## What it does

- **Tracks fires across a whole year.** It groups each day's hotspots into fires with DBSCAN, then joins fires from different days into one event if they are within 1.5 km and at most 2 days apart.
- **Labels each fire from its own later history.** A fire is "large" if, over its whole life, its hotspots covered 10 km² or more of 375 m cells. No hand labelling.
- **Predicts from day one only.** The model sees the fire's first-day size, power, number of satellite passes, share of night detections, brightness, latitude and month, plus that day's weather from NASA POWER.
- **Scores the last week's new fires** on a [live map](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html), with the top 10% risk band in pink. A [GitHub Action](.github/workflows/refresh-map.yml) reruns it every day at 06:30 UTC.
- **Checks its own static-source filter** against NASA's labels for gas flares and industrial sites.

The original five-day tracker is still here: [fires_map.html](https://ibaadgeo.github.io/wildfire-tracker/fires_map.html) shows every hotspot in northern Australia from the 15th to the 19th of December 2026, coloured by fire (see [The five-day tracker](#the-five-day-tracker)).

## Results

<img src="results/pr_curves.png" width="560" alt="Precision against recall on the 2024 test year for three rankings. Gradient boosting (PR-AUC 0.45) sits above logistic regression (0.40) and the day-one size rule (0.37) along most of the curve. A dotted line at 3.1% marks random ranking.">

All numbers are on 2024. The model was trained and tuned on 2023 only. Of the 134,798 fires that started in 2024, 4,185 (3.1%) grew past 10 km².

| Ranking | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| Day-one size rule (most hotspots first) | 57.7% | 0.37 |
| Logistic regression | 61.4% | 0.40 |
| **Gradient boosting** | **63.9%** | **0.45** |

"Large fires in the top 10%" is the alert-budget test: if a team could only watch 10% of new fires, what share of the fires that became large would they be watching? A random pick would get 10%. PR-AUC summarises the whole curve above; random scores 0.03.

<img src="docs/media/budget.webp" width="620" alt="Animation: as the alert budget grows from 1% to 30% of new 2024 fires, the share of large fires caught rises for both rankings. Gradient boosting stays above the size rule throughout, reaching 64% against 58% at a 10% budget.">

The gap holds at every budget. At 1% the model catches 25% of large fires and the size rule 22%.

**By country** (each country's own top 10%):

| Country | Fires | Large | Size rule | Gradient boosting |
|---|---:|---:|:---:|:---:|
| Australia | 35,804 | 1,392 | 63.8% | 70.7% |
| Brazil | 75,379 | 1,866 | 54.4% | 53.2% |
| Canada | 5,444 | 685 | 43.2% | 47.6% |
| United States | 18,171 | 242 | 66.5% | 80.6% |

Every country had more than 30 large fires, so all four are scored.

### What it leans on

<img src="results/importance.png" width="520" alt="Bar chart of permutation importance. Hull area on day one is by far the largest at 0.33, then absolute latitude 0.06, hotspot count 0.04, night share 0.03 and month 0.02. Weather values are all under 0.015.">

The area a fire covers on its first day matters far more than anything else. Latitude and month come next: they stand in for climate and season, but they also partly tell the model where it is.

Two extra runs test this:

| Run | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| Full model | 63.9% | 0.449 |
| Without latitude and month | 60.5% | 0.421 |
| Without weather | 64.7% | 0.449 |

Taking out latitude and month costs about 3 points, so the model gains something from knowing the region and season but does not depend on it. Taking out the weather changes nothing. I expected wind and dryness to help, and they don't, at least not as daily values averaged over a 0.5° cell (about 55 km). My guess is that a fire's first day already shows how it is responding to the conditions it is burning in.

I also checked a second definition of "large", lasting 4 days or more, so the result does not hang on one threshold. Gradient boosting puts 41.5% of those fires in its top 10%, against 30.6% for the size rule. The order of the three methods stays the same.

### Two fires the model saw on day one

<img src="docs/media/two_fires.webp" width="820" alt="Animation of two 2024 fires in the western United States, day by day. Left: a fire that covered about 14 km² on its first day, ranked in the top 1%, grew to 140 km² over 10 days. Right: a fire with 6 hotspots on day one, ranked outside the top 10% (top 29%), grew to 292 km² over 7 days.">

Both fires passed 10 km². The one on the left already had 75 hotspots over 14 km² on its first day, so the model put it in its top 1%. The one on the right started with 6 hotspots and ran to 292 km² in a week. On day one it looked like thousands of other small fires, and the model ranked it in its top 29%. This is the case the day-one approach cannot fix: some fires start small and grow later.

### Where it fails

<img src="docs/media/season.webp" width="820" alt="Animation of 2024 month by month. Each frame maps that month's new fires in the Americas and Australia, with fires that grew past 10 km² in pink. Brazil fills with pink in August and September; Australia has most large fires in October and November; Canada peaks in July and August.">

Of the 1,512 large fires the model missed (ranked outside its top 10%), 1,061 were in Brazil, and 943 started in August or September. Brazil alone had 1,448 large fires start in those two months, more than any other country had all year. That is the peak of the Amazon and Cerrado burning season, when tens of thousands of fires start each month and most are small agricultural burns. In Brazil the model does no better than the size rule. Land use (pasture clearing against forest) is probably what separates them, and the model has no land-use data.

On the live map, most of the pink dots are in Australia. December is Australia's main fire season and the model learned that from latitude and month, so read the live risk scores as relative within the week.

### The static-source check

The tracker flags a cluster as a possible gas flare or industrial site if it appears every day in a 5-day window, never moves more than 1 km, and stays under 2 km². I ran that rule over all of 2024 in consecutive 5-day windows (3.84 million detections) and compared it per detection with NASA's own `type` label.

| | |
|---|---|
| Detections NASA labels static | 101,644 |
| Detections the rule flags | 36,656 |
| Precision (flagged that are labelled static) | 0.50 |
| Recall (labelled static that are flagged) | 0.18 |

The rule is weak. It misses big industrial sites such as the steelworks near Vitória, Brazil, the Chicago and Gary steel mills, and the Houston and Beaumont refineries, because they are larger than 2 km² or drop out on cloudy days. About 16,900 of its flags were detections NASA labels as vegetation fires. The training data does not use the rule: it drops every detection NASA does not label as a vegetation fire.

## What published work says

**Large fires are rare but burn most of the area.** In Canada from 1959 to 1997, fires over 200 ha were 3.1% of all fires and about 97% of the area burned (Stocks et al., 2002). My "large" class, 10 km² (1,000 ha), is 3.2% of 2023 events. That is why the alert-budget test matters: a short list that holds most of the large fires holds most of the burning.

**Farmland fires behave differently.** The Global Fire Atlas tracked 13.3 million fires from 2003 to 2016 and found that a few large fires dominate burned area in sparsely populated arid and boreal regions, while in farmed and human-dominated landscapes it is many small fires from dense ignitions (Andela et al., 2019). That fits where my model works best (the United States and Australia) and where it fails (the Brazilian burning season).

**Land use is the missing input in Brazil.** In Mato Grosso, Pará and Rondônia, fires escaping from managed pastures caused up to 52% of the burned forest edges next to burned pastures (Cano-Crespo et al., 2015). In the Brazilian Amazon from 2003 to 2019, about a third of each year's active fires were within 1 km of land deforested that year (Silveira et al., 2020). A day-one satellite snapshot cannot see whether a burn sits on pasture next to forest, which is my best guess for why Brazil's misses look like everyone else's small fires.

**Predicting size at ignition is hard everywhere.** For Alaskan boreal forest, Coffield et al. (2019) sorted ignitions into small, medium and large fires with 50.4 ± 5.2% accuracy using two inputs, vapour pressure deficit and nearby spruce cover; random forests and neural networks did no better than one decision tree. Their weather mattered and mine did not. The difference may be timing: their model sees only the ignition point, while mine sees the fire's whole first day, which already carries the weather's effect. Their metric is different from mine, so the numbers can't be compared directly.

**Tracking from VIIRS hotspots is an established method.** Chen et al. (2022) tracked California fires from the same 375 m VIIRS detections, clustering them every half day and adding each cluster to an existing fire or starting a new one. My tracker is a simpler daily version of the same idea.

**Static sources need a different sensor mode.** VIIRS Nightfire uses the near- and short-wave infrared bands at night to pick out gas flares and industrial sites such as steel mills, and fits each one's temperature (Elvidge et al., 2013). That is a better route than my persistence rule, which missed the large steelworks and refineries.

## Method at a glance

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/method-dark.svg">
  <img src="docs/media/method.svg" width="820" alt="Method figure in six steps: a year of VIIRS hotspots, daily DBSCAN clusters, fire events joined across days, a day-one snapshot with weather, a label from the event's whole life, and ranking new fires. The day-one and label steps are highlighted in pink.">
</picture>

<sub>Drawn by <a href="docs/method_figure.py"><code>docs/method_figure.py</code></a>.</sub>

1. **Data.** NASA FIRMS yearly country files of the VIIRS S-NPP 375 m standard product for 2023 and 2024. I keep only detections NASA labels `type 0` (vegetation fire) and drop low confidence.
2. **Daily clusters.** DBSCAN on each day separately, with haversine distance, eps 1.5 km and at least 3 hotspots. The coordinates go in as radians and eps as 1.5 / 6,371.
3. **Fire events.** Two clusters belong to one event if any of their hotspots are within 1.5 km and the clusters are at most 2 days apart. One missed day is common (cloud, or a gap between passes). A union-find over all these links gives events that can last weeks. I cluster day by day because clustering a whole year at once would join a fire to anything that burned on the same ground months later.
4. **Day-one features.** Only hotspots from the event's first UTC day: count, total, max and mean fire radiative power (FRP), convex-hull area, number of overpasses, share at night, max I4 brightness, absolute latitude and month. Weather is from NASA POWER for the 0.5° cell the fire starts in: max temperature, mean humidity, max wind, rain that day and rain over the previous 30 days.
5. **Label.** The number of distinct 375 m cells the event's hotspots fell in over its whole life, times the cell area (0.14 km²). I used cells, not a hull around them, so two neighbouring burns joined into one event don't get the unburnt ground between them counted. The threshold, 10 km², is the largest round number that marks 3 to 10% of 2023 fires as large (3.2%). It stays fixed for 2024.
6. **Edges of the year.** Fires starting in the last 14 days of a year are dropped, since the file ends before their story does, and so are fires starting on the 1st or 2nd of January, which may have started in December.
7. **Models.** The day-one size rule, logistic regression (log-scaled, class-balanced) and scikit-learn's HistGradientBoostingClassifier (class-balanced). I tuned the boosted model with cross-validation inside 2023, grouped by month, so fires from the same weeks never sit on both sides of a split.

### What is observed and what is modelled

| Layer | Status | Source |
|---|---|---|
| Hotspot positions, times, FRP, `type` label | Observed (satellite) | NASA FIRMS |
| Daily weather per 0.5° cell, 2023 and 2024 | Modelled reanalysis (MERRA-2 based) | NASA POWER |
| Weather on the live map | Modelled (forecast model, recent days) | Open-Meteo |
| Fire events and their footprint | **Derived** by this project | `events.py` |
| Risk scores | **Estimated** by the model | `model.py`, `score_live.py` |

### Live map caveats

- **Sensor.** The model trained on S-NPP. The S-NPP near-real-time feed has been empty since at least the 13th of December 2026, so the live map uses NOAA-20. It carries the same VIIRS instrument but passes at different times, so hotspot and overpass counts can differ a little from what the model learned on.
- **Region.** The boxes around the four countries also take in parts of Mexico and the countries next to Brazil.
- **Unknown starts.** Fires already burning on the first day of the 7-day window are shown in grey and not scored, because their real first day is unknown.
- **The last day.** Fires first seen on the latest day may have only part of that day's passes in the file.
- **Refresh.** The [refresh workflow](.github/workflows/refresh-map.yml) runs `score_live.py` every day at 06:30 UTC and commits the new map. If FIRMS or Open-Meteo is down, that day's run fails and the previous map stays up.

## The five-day tracker

The first part of this project tracks fires over five days in one region. It clusters all five days together so a fire keeps one ID, then records each fire's hotspots, total FRP, centre and hull area per day, and how far its centre moved.

For northern Australia from the 15th to the 19th of December 2026 (NOAA-20, 10,058 detections after dropping low confidence) it found 309 fires and 311 noise points. The largest, about 30 km southeast of Forsayth, Queensland, had 613 hotspots over four days and grew from 7 km² to 90 km². I checked it against the FIRMS Fire Map at the same place and dates.

<img src="top5_fires.png" width="820" alt="Five small charts of hotspot count per day for the five largest fires in northern Australia, 15th to 19th of December 2026">

The drop on the 19th is the download, not the fires: that day was still in progress.

## About this project

This is part of my wider learning in coding, data, machine learning and geoscience, and a step from my usual geoscience work into prediction. It uses public, citable data only, and every number in this README comes from a run of the code in this repository (`results/metrics.json`, `results/static_check.json`, `results/live.json`).

Next steps I would try: land cover and fuel type (to help in Brazil), terrain slope, and weather at the fire's own location from a finer grid.

## Built with

- **Python:** pandas, NumPy, SciPy, scikit-learn (DBSCAN, BallTree, HistGradientBoostingClassifier, logistic regression, permutation importance), matplotlib, folium.
- **Data:** NASA FIRMS yearly country files and the 7-day global near-real-time files; NASA POWER daily point API; Open-Meteo forecast API.
- **Hosting:** GitHub Pages.

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python test_events.py              # tracking checks
python test_wildfires.py           # clustering checks
python events.py                   # download 8 yearly files (about 760 MB) and build fire events
python model.py                    # weather, training, 2024 test, charts -> results/
python static_check.py             # static-source rule vs NASA labels
python score_live.py               # score the last week's new fires -> risk_map.html
python docs/animations.py          # animated figures -> docs/media/*.webp
python docs/map_tour.py            # hero animation of the live map (needs playwright and Edge)
python wildfires.py --area 129,-20,146,-10 --days 5   # the five-day tracker
```

No keys are needed for any of these. The five-day tracker can use a FIRMS MAP_KEY from the `FIRMS_MAP_KEY` environment variable; without one it uses the public 7-day file. The first weather run makes about 9,400 requests to NASA POWER and takes over an hour; everything is cached in `data/` (not in the repository).

## References

<details>
<summary><b>Data and papers</b> (DOIs checked against Crossref)</summary>

- NASA FIRMS (2026) *Fire Information for Resource Management System*. Available at: https://firms.modaps.eosdis.nasa.gov/.
- NASA FIRMS (2026) *VIIRS (S-NPP) I Band 375 m Active Fire locations, standard product, yearly country files 2023 and 2024*, downloaded from https://firms.modaps.eosdis.nasa.gov/country/.
- NASA FIRMS (2026) *NRT VIIRS 375 m Active Fire product, NOAA-20* (VJ114IMGTDL_NRT). doi:10.5067/FIRMS/VIIRS/VJ114IMGT_NRT.002.
- NASA POWER (2026) *Prediction Of Worldwide Energy Resources, daily point API, community AG*. NASA Langley Research Center. Available at: https://power.larc.nasa.gov/.
- Open-Meteo (2026) *Weather forecast API*. CC BY 4.0. Available at: https://open-meteo.com/.
- Schroeder, W., Oliva, P., Giglio, L. and Csiszar, I. A. (2014) 'The new VIIRS 375 m active fire detection data product: algorithm description and initial assessment', *Remote Sensing of Environment*, 143, pp. 85–96. doi:10.1016/j.rse.2013.12.008.
- Andela, N., Morton, D. C., Giglio, L., Paugam, R., Chen, Y., Hantson, S., van der Werf, G. R. and Randerson, J. T. (2019) 'The Global Fire Atlas of individual fire size, duration, speed and direction', *Earth System Science Data*, 11(2), pp. 529–552. doi:10.5194/essd-11-529-2019.
- Cano-Crespo, A., Oliveira, P. J. C., Boit, A., Cardoso, M. and Thonicke, K. (2015) 'Forest edge burning in the Brazilian Amazon promoted by escaping fires from managed pastures', *Journal of Geophysical Research: Biogeosciences*, 120(10), pp. 2095–2107. doi:10.1002/2015JG002914.
- Chen, Y., Hantson, S., Andela, N., Coffield, S. R., Graff, C. A., Morton, D. C., Ott, L. E., Foufoula-Georgiou, E., Smyth, P., Goulden, M. L. and Randerson, J. T. (2022) 'California wildfire spread derived using VIIRS satellite observations and an object-based tracking system', *Scientific Data*, 9, 249. doi:10.1038/s41597-022-01343-0.
- Coffield, S. R., Graff, C. A., Chen, Y., Smyth, P., Foufoula-Georgiou, E. and Randerson, J. T. (2019) 'Machine learning to predict final fire size at the time of ignition', *International Journal of Wildland Fire*, 28(11), pp. 861–873. doi:10.1071/WF19023.
- Elvidge, C. D., Zhizhin, M., Hsu, F.-C. and Baugh, K. (2013) 'VIIRS Nightfire: satellite pyrometry at night', *Remote Sensing*, 5(9), pp. 4423–4449. doi:10.3390/rs5094423.
- Ester, M., Kriegel, H.-P., Sander, J. and Xu, X. (1996) 'A density-based algorithm for discovering clusters in large spatial databases with noise', *Proceedings of KDD-96*, pp. 226–231.
- Pedregosa, F. et al. (2011) 'Scikit-learn: machine learning in Python', *Journal of Machine Learning Research*, 12, pp. 2825–2830.
- OpenStreetMap contributors (2026) *Map tiles*. ODbL 1.0.
- Silveira, M. V. F. et al. (2020) 'Drivers of fire anomalies in the Brazilian Amazon: lessons learned from the 2019 fire crisis', *Land*, 9(12), 516. doi:10.3390/land9120516.
- Stocks, B. J. et al. (2002) 'Large forest fires in Canada, 1959–1997', *Journal of Geophysical Research: Atmospheres*, 107(D1). doi:10.1029/2001JD000484.

Data accessed on the 20th of December 2026.

</details>

## Notices

This is a learning project. It is not a professional or commissioned study and is not built for emergency or operational use.

## Licence

© 2026 Ibaad Sidik. The code and project text are my work; the data belong to their sources.

Code: [MIT](LICENSE). Data keep their sources' terms. FIRMS, NASA POWER and Open-Meteo data are free to use with credit.
