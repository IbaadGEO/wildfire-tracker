# Wildfire Tracker from Space

**On the first day of this fire, the satellite saw six hotspots. A week later its hotspots covered 292 km².** It's the one on the right.

I rank new fires in Australia, Brazil, Canada and the United States by how likely they are to grow large. **[Open today's map](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html)**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/two_fires-dark.gif">
  <img src="docs/media/two_fires.gif" width="820" alt="Animation of two 2024 fires in the western United States, day by day. Left: a fire that covered about 14 km² on its first day, ranked in the top 1%, grew to 140 km² over 10 days. Right: a fire with 6 hotspots on day one, ranked outside the top 10% (top 29%), grew to 292 km² over 7 days.">
</picture>

I wouldn't have been watching it. My model ranks every new fire at the end of its first day, and this one came in the top 29%. The fire on the left, with 75 hotspots over about 14 km², made the top 1%. I'd like to know how well the model does on fires that start small, because the overall score doesn't separate those out.

## You can watch one fire in ten

Say you can only keep an eye on 10% of new fires. The obvious choice is the ones with the most hotspots on day one, so that's what I had to beat.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/watch-dark.svg">
  <img src="docs/media/watch-light.svg" width="100%" alt="Two grids of 100 dots, each dot 1% of the fires that grew large in 2024. Picking the most hotspots catches 58 and misses 42. Picking with the model catches 64 and misses 36.">
</picture>

I trained and tuned on 2023, then ranked the 134,798 fires I tracked in 2024. Of those, 4,185 (3.1%) grew large, meaning the 375 m cells with hotspots added up to at least 10 km². The actual area burnt inside those cells is unknown.

| Ranking | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| Day-one size rule (most hotspots first) | 57.7% | 0.37 |
| Logistic regression | 61.4% | 0.40 |
| **Gradient boosting** | **63.9%** | **0.45** |

With room for only 1% of new fires, the model still caught 25% of the large ones, against 22% for hotspot count. [Move through every list size](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#budget).

<details>
<summary>Precision and recall across the full ranking</summary>

<img src="docs/media/pr_curves.gif" width="560" alt="Animation: precision against recall on the 2024 test year for three rankings. Gradient boosting (PR-AUC 0.45) sits above logistic regression (0.40) and the day-one size rule (0.37) along most of the curve. A dotted line at 3.1% marks random ranking.">

<sub>[Pause or step through](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#pr_curves)</sub>

Recall tells me what share of all large fires made the list. Precision tells me what share of the fires on that list grew large. PR-AUC summarises how the two change as I extend the list. A random ranking would score about 0.03.

</details>

## This week's list

<a href="https://ibaadgeo.github.io/wildfire-tracker/risk_map.html"><img src="docs/media/map_tour.gif" width="100%" alt="The map zooms into eastern Bolivia and opens a fire with 99 hotspots on its first day and a model score of 1.00."></a>

**[Open the live map](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html)** and select a fire to see what the satellite picked up on its first day. Pink marks the highest-scoring 10% that week. Grey fires were already burning when the seven-day window opened, so I couldn't tell when they started.

The scores rank fires within the week, so 1.00 doesn't mean a fire is certain to grow large. The map uses NOAA-20 and Open-Meteo while I trained on S-NPP and NASA POWER, so pass times and weather inputs differ. Its boundaries include parts of neighbouring countries, and the latest day may still be missing passes. It [refreshes daily](.github/workflows/refresh-map.yml) at 06:30 UTC, and if a source is down the previous map stays online.

<sub>Replay of the 16th to the 23rd of December 2026. Basemap © OpenStreetMap contributors.</sub>

## Where the list fails

| Country | Fires | Large | Size rule | Gradient boosting |
|---|---:|---:|:---:|:---:|
| Australia | 35,804 | 1,392 | 63.8% | 70.7% |
| Brazil | 75,379 | 1,866 | 54.4% | 53.2% |
| Canada | 5,444 | 685 | 43.2% | 47.6% |
| United States | 18,171 | 242 | 66.5% | 80.6% |

These are shares of each country's own large fires caught in its own top 10%. In Brazil, hotspot count did slightly better than my model. On the combined list, 1,061 of the 1,512 large fires I missed were Brazilian.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/seasons-dark.svg">
  <img src="docs/media/seasons-light.svg" width="100%" alt="Daily counts of fires that grew large in 2024 for Australia, Brazil, Canada and the United States. Brazil peaks from August to September. Grey bands mark five stretches with no detections in any country, and counts jump straight after the longer ones.">
</picture>

Brazil had 1,448 large fires in August and September alone, more than any other country here had all year. [See 2024 day by day](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#calendar) or [month by month on a map](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#season).

The grey bands are a problem I noticed while drawing this chart. On 19 days in five stretches, NASA's S-NPP files have no detections in any of the four countries. Fires that start during a gap, or burn through it, all look new on the day detections return. That's how Canada gets 88 large fires on the 16th of July. When I tracked fires across the gap as if those days didn't exist, 51 were left, so 37 of them were older fires counted again.

The scores barely move. I ran the saved model on two corrected versions of 2024:

| 2024 test | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| As scored above | 63.9% | 0.449 |
| Fires tracked across the gaps | 63.6% | 0.442 |
| Leaving out fires next to a gap | 63.7% | 0.424 |

PR-AUC drops most in the last row partly because fires next to a gap grew large more often, so fewer large ones are left to find. The size rule falls too, and stays behind the model in both. The 2023 training files have no gap like this.

I'd also try adding land cover. Two fires can look alike on day one, but a burn on pasture might border a forest. Research on fires escaping managed pastures in the Brazilian Amazon gave me the idea (Cano-Crespo et al., 2015).

## The weather didn't help

| Run | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| Full model | 63.9% | 0.449 |
| Without latitude and month | 60.5% | 0.421 |
| Without weather | 64.7% | 0.449 |

I expected wind and dry conditions to matter. Taking the weather out left PR-AUC at 0.449 and caught slightly more large fires. The strongest predictor was the area inside a boundary drawn around the outermost hotspots on day one. My weather was coarse, with daily values for a 0.5° grid cell, so I'd want to try local measurements before concluding anything about the weather itself.

<details>
<summary>Which inputs mattered most?</summary>

<img src="results/importance.png" width="520" alt="Bar chart of permutation importance. Hull area on day one is by far the largest at 0.33, then absolute latitude 0.06, hotspot count 0.04, night share 0.03 and month 0.02. Weather values are all under 0.015.">

I also tried ranking fires by whether they'd last at least four days. Gradient boosting picked up 41.5% of those fires in the top 10%, compared with 30.6% for hotspot count.

</details>

## How I tracked 284,313 fires

1. I downloaded the 2023 and 2024 VIIRS S-NPP files from NASA FIRMS and kept vegetation fires (`type 0`) after removing low-confidence detections.
2. I used DBSCAN to group each day's hotspots, with a 1.5 km radius and a minimum of three detections. I linked groups up to two days apart if any of their hotspots were within 1.5 km of each other. That allows for a missed day.
3. For each event I used the first UTC day's hotspot count, spread, radiative power, brightness, satellite passes and share of night detections. I also included absolute latitude, month and NASA POWER weather data, including rainfall over the previous 30 days.
4. I used the full event history to calculate its footprint. I chose the 10 km² threshold using 2023 and kept it fixed for 2024. I excluded fires first seen on the first two or last 14 days of each year because the yearly files could cut them short.
5. I compared hotspot count with class-balanced logistic regression and gradient boosting. I grouped the 2023 cross-validation splits by month and kept 2024 for testing.

<details>
<summary>Could I filter out gas flares and industrial sites?</summary>

I flagged clusters that appeared every day for five days, moved no more than 1 km and stayed under 2 km². Across 3.84 million detections in 2024, only half of my flags matched NASA's static-source labels. I picked up just 18% of the detections NASA labelled as static. I used NASA's vegetation labels for training.

</details>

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
python gap_check.py                # 2024 scores with the satellite gaps corrected (a few minutes)
python score_live.py               # score the last week's new fires -> risk_map.html
python docs/calendar_data.py       # daily counts for the 2024 calendar -> docs/days_2024.json
python docs/animations.py          # animated figures -> docs/media/*.gif
python docs/readme_figures.py      # watch list and season strips on this page
python docs/map_tour.py            # animation of the live map (needs playwright and Edge)
python wildfires.py --area 129,-20,146,-10 --days 5   # the five-day tracker
```

You can run everything without an API key. The five-day tracker also accepts `FIRMS_MAP_KEY`. The first weather download makes around 9,400 requests to NASA POWER and takes over an hour. Later runs use the cache in `data/`.

The results are in [metrics.json](results/metrics.json), [static_check.json](results/static_check.json), [gap_check.json](results/gap_check.json) and [live.json](results/live.json). I used [method_figure.py](docs/method_figure.py) to draw the tracking diagram.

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

This is a learning project.

## Licence

© 2026 [Ibaad Sidik](https://github.com/IbaadGEO). The code is available under the [MIT licence](LICENSE). The data remain subject to each provider's terms and attribution requirements.
