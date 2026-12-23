<div align="center">

# Wildfire Tracker from Space

**If you could only keep an eye on 10% of new fires, which ones would you pick?**

[Open the live map](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html) · [2024 day by day](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#calendar) · [Results](#results) · [How I tracked the fires](#how-i-tracked-the-fires) · [Run it locally](#run-it-locally) · [References](#references)

<a href="https://ibaadgeo.github.io/wildfire-tracker/risk_map.html"><img src="docs/media/map_tour.gif" width="820" alt="The map zooms into eastern Bolivia and opens a fire with 99 hotspots on its first day and a model score of 1.00."></a>

<sub>Map replay from the 16th to the 23rd of December 2026. Basemap © OpenStreetMap contributors. [Pause or step through](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#map_tour)</sub>

<sub>By [Ibaad Sidik](https://github.com/IbaadGEO)</sub>

</div>

My first thought was to pick the fires with the most hotspots on day one. I wanted to see how much better I could do with a machine learning model.

I tracked 284,313 fire events across Australia, Brazil, Canada and the United States. I trained and tuned the model on 2023, then ranked the fires in 2024 using only what I knew by the end of their first day.

**The top 10% of my model's list included 63.9% of the fires that grew large.** Sorting by hotspot count alone picked up 57.7%. In Brazil, the simpler approach actually did slightly better.

## Results

Of the 134,798 fires I tracked in 2024, 4,185 (3.1%) reached my threshold for a large fire. I counted each 375 m grid cell once, even if the satellite picked up hotspots there on several days. If those cells covered at least 10 km², I counted the fire as large. The actual area burnt within those cells is unknown.

| Ranking | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| Day-one size rule (most hotspots first) | 57.7% | 0.37 |
| Logistic regression | 61.4% | 0.40 |
| **Gradient boosting** | **63.9%** | **0.45** |

<img src="docs/media/budget.gif" width="620" alt="Animation: as the alert budget grows from 1% to 30% of new 2024 fires, the share of large fires caught rises for both rankings. Gradient boosting stays above the size rule throughout, reaching 64% against 58% at a 10% budget.">

<sub>[Pause or step through](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#budget)</sub>

Even if I cut the list down to 1% of new fires, the model still picked up 25% of the large ones, compared with 22% for hotspot count.

<details>
<summary>Precision and recall across the full ranking</summary>

<img src="docs/media/pr_curves.gif" width="560" alt="Animation: precision against recall on the 2024 test year for three rankings. Gradient boosting (PR-AUC 0.45) sits above logistic regression (0.40) and the day-one size rule (0.37) along most of the curve. A dotted line at 3.1% marks random ranking.">

<sub>[Pause or step through](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#pr_curves)</sub>

Recall tells me what share of all large fires made the list. Precision tells me what share of the fires on that list grew large. PR-AUC summarises how the two change as I extend the list. A random ranking would score about 0.03.

</details>

### The fire I would have missed

<img src="docs/media/two_fires.gif" width="820" alt="Animation of two 2024 fires in the western United States, day by day. Left: a fire that covered about 14 km² on its first day, ranked in the top 1%, grew to 140 km² over 10 days. Right: a fire with 6 hotspots on day one, ranked outside the top 10% (top 29%), grew to 292 km² over 7 days.">

<sub>[Pause or step through](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#two_fires)</sub>

The fire on the left had 75 hotspots spread over about 14 km² on day one. It made the top 1%.

The one on the right had just six hotspots. It fell outside the top 10%, then reached 292 km² in a week. I'd like to know how well the model does specifically on fires that start small. The overall score doesn't separate those out.

### Where the model struggled

I ranked each country's fires separately to see how many large fires made its own top 10%.

| Country | Fires | Large | Size rule | Gradient boosting |
|---|---:|---:|:---:|:---:|
| Australia | 35,804 | 1,392 | 63.8% | 70.7% |
| Brazil | 75,379 | 1,866 | 54.4% | 53.2% |
| Canada | 5,444 | 685 | 43.2% | 47.6% |
| United States | 18,171 | 242 | 66.5% | 80.6% |

On the combined list, 1,061 of the 1,512 large fires I missed were in Brazil. In August and September alone, Brazil had 1,448 large fires, more than any other country in the study had all year.

<img src="docs/media/season.gif" width="820" alt="Animation of 2024 month by month. Each frame maps that month's new fires in the Americas and Australia, with fires that grew past 10 km² in pink. Brazil fills with pink in August and September; Australia has most large fires in October and November; Canada peaks in July and August.">

<sub>[Pause or step through](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#season)</sub>

I'd try adding land cover next. Two fires can look similar on day one, but I'd like to know whether a burn on pasture borders a forest. Research on fires spreading from managed pastures in the Brazilian Amazon gave me a reason to test that idea (Cano-Crespo et al., 2015). I haven't tested it yet.

### Did the weather help?

I expected wind and dry conditions to make a difference. When I took the weather data out, PR-AUC stayed at 0.449 and the share of large fires in the top 10% went up slightly.

| Run | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| Full model | 63.9% | 0.449 |
| Without latitude and month | 60.5% | 0.421 |
| Without weather | 64.7% | 0.449 |

The strongest predictor was the area inside a boundary drawn around the outermost hotspots on day one. The weather data was much coarser, with daily values for a 0.5° grid cell. I'd want to try more local measurements before drawing any conclusions about the weather itself.

<details>
<summary>Which inputs mattered most?</summary>

<img src="results/importance.png" width="520" alt="Bar chart of permutation importance. Hull area on day one is by far the largest at 0.33, then absolute latitude 0.06, hotspot count 0.04, night share 0.03 and month 0.02. Weather values are all under 0.015.">

I also tried ranking fires by whether they'd last at least four days. Gradient boosting picked up 41.5% of those fires in the top 10%, compared with 30.6% for hotspot count.

</details>

## How I tracked the fires

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/method-dark.svg">
  <img src="docs/media/method.svg" width="820" alt="Method figure in six steps: a year of VIIRS hotspots, daily DBSCAN clusters, fire events joined across days, a day-one snapshot with weather, a label from the event's whole life, and ranking new fires. The day-one and label steps are highlighted in pink.">
</picture>

1. I downloaded the 2023 and 2024 VIIRS S-NPP files from NASA FIRMS and kept vegetation fires (`type 0`) after removing low-confidence detections.
2. I used DBSCAN to group each day's hotspots, with a 1.5 km radius and a minimum of three detections. I linked groups up to two days apart if any of their hotspots were within 1.5 km of each other. That allows for a missed day.
3. For each event I used the first UTC day's hotspot count, spread, radiative power, brightness, satellite passes and share of night detections. I also included absolute latitude, month and NASA POWER weather data, including rainfall over the previous 30 days.
4. I used the full event history to calculate its footprint. I chose the 10 km² threshold using 2023 and kept it fixed for 2024. I excluded fires first seen on the first two or last 14 days of each year because the yearly files could cut them short.
5. I compared hotspot count with class-balanced logistic regression and gradient boosting. I grouped the 2023 cross-validation splits by month and kept 2024 for testing.

<details>
<summary>Could I filter out gas flares and industrial sites?</summary>

I flagged clusters that appeared every day for five days, moved no more than 1 km and stayed under 2 km². Across 3.84 million detections in 2024, only half of my flags matched NASA's static-source labels. I picked up just 18% of the detections NASA labelled as static. I used NASA's vegetation labels for training.

</details>

## Reading the live map

[Open the map](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html) and select a fire to see what the satellite picked up on its first day. Pink marks the highest-scoring 10% that week. Grey means the fire was already there when the seven-day window opened, so I couldn't tell when it started.

The scores rank fires within that week. A score of 1.00 doesn't mean a fire is certain to grow large.

- The map uses NOAA-20 and Open-Meteo. I trained on S-NPP and NASA POWER, so pass times and weather inputs differ.
- The map boundaries include parts of neighbouring countries. The latest day may still be missing satellite passes.
- The [daily refresh](.github/workflows/refresh-map.yml) is scheduled for 06:30 UTC. If a data source is unavailable, the previous map stays online.

<details>
<summary>Where I started with five days in northern Australia</summary>

My [original tracker](https://ibaadgeo.github.io/wildfire-tracker/fires_map.html) grouped five days of hotspots together. From the 15th to the 19th of December 2026, it identified 309 fires from 10,058 detections. The largest was about 30 km southeast of Forsayth, Queensland. Its footprint grew from 7 km² to 90 km² over four days.

<img src="top5_fires.png" width="820" alt="Five small charts of hotspot count per day for the five largest fires in northern Australia, 15th to 19th of December 2026">

I downloaded the data partway through the 19th, which explains the drop in detections.

</details>

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python test_events.py              # tracking checks
python test_wildfires.py           # clustering checks
python test_live.py                # download retry checks
python events.py                   # download 8 yearly files (about 760 MB) and build fire events
python model.py                    # weather, training, 2024 test, charts -> results/
python static_check.py             # static-source rule vs NASA labels
python score_live.py               # score the last week's new fires -> risk_map.html
python docs/calendar_data.py       # daily counts for the 2024 calendar -> docs/days_2024.json
python docs/animations.py          # animated figures -> docs/media/*.gif
python docs/map_tour.py            # hero animation of the live map (needs playwright and Edge)
python wildfires.py --area 129,-20,146,-10 --days 5   # the five-day tracker
```

You can run everything without an API key. The five-day tracker also accepts `FIRMS_MAP_KEY`. The first weather download makes around 9,400 requests to NASA POWER and takes over an hour. Later runs use the cache in `data/`.

The results are in [metrics.json](results/metrics.json), [static_check.json](results/static_check.json) and [live.json](results/live.json). I used [method_figure.py](docs/method_figure.py) to draw the tracking diagram.

## References

<details>
<summary><b>Data and papers</b></summary>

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

This is a learning project and isn't suitable for emergency decisions.

## Licence

© 2026 [Ibaad Sidik](https://github.com/IbaadGEO). The code is available under the [MIT licence](LICENSE). The data remain subject to each provider's terms and attribution requirements.
