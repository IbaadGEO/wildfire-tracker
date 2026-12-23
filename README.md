<div align="center">

# Wildfire tracker

**Ranking new wildfires in four countries by the chance of growing past 10 km², from first-day satellite detections**

[![Live map](https://img.shields.io/badge/live_map-updated_daily-E8447A?style=flat-square)](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html) ![Data: public and cited](https://img.shields.io/badge/data-public_%26_cited-2f9e44?style=flat-square) [![Code: MIT](https://img.shields.io/badge/code-MIT-868e96?style=flat-square)](LICENSE)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/two_fires-dark.gif">
  <img src="docs/media/two_fires.gif" width="820" alt="Two 2024 fires in the western United States, day by day. Left: 75 hotspots over about 14 km² on day 1, ranked in the top 1%, 140 km² after 10 days. Right: 6 hotspots on day 1, ranked in the top 29%, 292 km² after 7 days.">
</picture>

<sub>Two fires from the 2024 test year. Pink: detections on day 1, the only fire data used for the ranking. Left: ranked in the top 1%, 140 km² after 10 days. Right: ranked in the top 29%, 292 km² after 7 days.</sub>

| **284,313** | **4** | **134,798** | **63.9%** |
|:---:|:---:|:---:|:---:|
| fires tracked | countries | fires in the 2024 test | of large fires in the top 10% |

**[Open the live map](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html)** · [Ranking skill](#ranking-skill) · [Countries](#results-by-country) · [Weather](#effect-of-weather) · [Satellite gaps](#satellite-gaps-in-2024) · [Method](#method) · [References](#references)

<sub>By [Ibaad Sidik](https://github.com/IbaadGEO)</sub>

</div>

I grouped two years of NASA VIIRS hotspots (Schroeder et al., 2014) into individual fires in Australia, Brazil, Canada and the United States. A gradient boosting model was trained on 2023 and used to rank the fires of 2024 at the end of their first day. Hotspot count on day 1 is the baseline.

## Main results

- The model placed 63.9% of large fires in the top 10% of its ranking, against 57.7% for hotspot count and 61.4% for logistic regression.
- In the top 1%, it placed 25% of large fires, against 22% for hotspot count.
- Hotspot count was slightly better in Brazil: 54.4% against 53.2%.
- Removing the weather inputs did not lower the score (PR-AUC 0.449 in both runs).
- The extent of the fire on day 1 was the strongest predictor.

A large fire is one whose footprint reached 10 km², measured as the total area of 375 m cells with at least one detection. The burnt area within those cells was not measured. Large fires were 3.1% of the 2024 total (4,185 of 134,798). In Canada, fires over 2 km² made up 3.1% of all fires from 1959 to 1997 and about 97% of the area burnt (Stocks et al., 2002).

## Ranking skill

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/watch-dark.svg">
  <img src="docs/media/watch-light.svg" width="100%" alt="Two grids of 100 dots, each dot 1% of the large fires of 2024. Ranked by hotspot count, 58 are in the top 10%. Ranked by gradient boosting, 64 are.">
</picture>

| Ranking | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| Hotspot count | 57.7% | 0.37 |
| Logistic regression | 61.4% | 0.40 |
| **Gradient boosting** | **63.9%** | **0.45** |

<sub>2024 test year. PR-AUC is the area under the precision-recall curve. A random ranking would score 0.03.</sub>

Results for list sizes from 1% to 30% are in the [figure viewer](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#budget).

<img src="docs/media/pr_curves.gif" width="560" alt="Precision against recall on the 2024 test year. Gradient boosting (PR-AUC 0.45) is above logistic regression (0.40) and hotspot count (0.37) along most of the curve. A dotted line at 3.1% marks a random ranking.">

<sub>Recall is the share of all large fires that are on the list. Precision is the share of the list that grew large. [Pause or step through](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#pr_curves).</sub>

Coffield et al. (2019) classified Alaskan ignitions as small, medium or large with 50.4% accuracy from two variables, vapour pressure deficit and spruce cover. Their score is not directly comparable with a ranking, but it shows a similar limit on predicting final size at the start of a fire. Fires that began with few hotspots were not scored separately here.

## Results by country

| Country | Fires | Large | Hotspot count | Gradient boosting |
|---|---:|---:|:---:|:---:|
| Australia | 35,804 | 1,392 | 63.8% | **70.7%** |
| Brazil | 75,379 | 1,866 | **54.4%** | 53.2% |
| Canada | 5,444 | 685 | 43.2% | **47.6%** |
| United States | 18,171 | 242 | 66.5% | **80.6%** |

<sub>Share of each country's large fires in the top 10% of its own ranking. Highest in bold.</sub>

Brazil accounts for 1,061 of the 1,512 large fires outside the top 10% of the combined ranking.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/seasons-dark.svg">
  <img src="docs/media/seasons-light.svg" width="100%" alt="Large fires per day in 2024 by start date for Australia, Brazil, Canada and the United States. Brazil peaks from August to September. Grey bands mark five periods with no detections in any country.">
</picture>

Brazil had 1,448 large fires in August and September, more than any other country in the whole year. The [daily](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#calendar) and [monthly](https://ibaadgeo.github.io/wildfire-tracker/viewer.html#season) distributions are in the figure viewer.

The model has no information on land cover, which may explain part of the result in Brazil. Fires on managed pasture in the Brazilian Amazon escape into the neighbouring forest (Cano-Crespo et al., 2015), and about a third of active fires there from 2003 to 2019 were within 1 km of land deforested in the same year (Silveira et al., 2020). Land cover is the first input I would add.

## Effect of weather

| Run | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| All inputs | 63.9% | 0.449 |
| Without latitude and month | 60.5% | 0.421 |
| Without weather | 64.7% | 0.449 |

Weather came from NASA POWER as daily values on a 0.5° grid, about 50 km across. This is much coarser than a fire on its first day, so the result applies to these data and does not rule out an effect of local wind or humidity. Coffield et al. (2019) found vapour pressure deficit to be one of the two most useful variables in Alaska.

<img src="results/importance.png" width="520" alt="Permutation importance. Hull area on day 1 is highest at 0.33, then absolute latitude 0.06, hotspot count 0.04, night share 0.03 and month 0.02. All weather inputs are below 0.015.">

<sub>Permutation importance: the drop in PR-AUC when one input is shuffled. Hull area is the area inside a boundary around the outermost hotspots on day 1.</sub>

The same inputs were also used to rank fires by the chance of lasting at least four days. The top 10% held 41.5% of those fires with gradient boosting and 30.6% with hotspot count.

## Satellite gaps in 2024

The S-NPP files have no detections in any of the four countries on 19 days of 2024, in five periods (grey bands above). A fire that burned through a gap is counted as new when detections return. On the 16th of July, 88 large fires start in Canada; tracking across the gap reduces this to 51.

The saved model was scored again on two corrected versions of 2024:

| 2024 test | Large fires in the top 10% | PR-AUC |
|---|:---:|:---:|
| As reported | 63.9% | 0.449 |
| Fires tracked across the gaps | 63.6% | 0.442 |
| Fires next to a gap removed | 63.7% | 0.424 |

The model stayed ahead of hotspot count in both. Fires next to a gap were more often large, so removing them lowers the share of large fires from 3.1% to 2.7%, which lowers PR-AUC for any ranking. The 2023 training files have no gap of this kind.

## Live map

<a href="https://ibaadgeo.github.io/wildfire-tracker/risk_map.html"><img src="docs/media/map_tour.gif" width="100%" alt="Live map of new fires, zooming to eastern Bolivia and a fire with 99 hotspots on day 1 and a model score of 1.00."></a>

<sub>Map for the 16th to the 23rd of December 2026. Basemap © OpenStreetMap contributors.</sub>

The [map](https://ibaadgeo.github.io/wildfire-tracker/risk_map.html) scores fires that started in the last seven days and [updates daily](.github/workflows/refresh-map.yml) at 06:30 UTC. Pink marks the highest-scoring 10%. Grey fires were already burning when the seven days began and are not scored.

Scores give an order within the week and are not calibrated probabilities. The live inputs differ from the training data: NOAA-20 replaces S-NPP, and Open-Meteo replaces NASA POWER. The map areas include parts of neighbouring countries, and the latest day may be incomplete.

## Method

1. VIIRS S-NPP detections for 2023 and 2024 were downloaded from NASA FIRMS. Vegetation fires (`type 0`) were kept and low-confidence detections removed.
2. Each day's hotspots were clustered with DBSCAN (Ester et al., 1996), using a 1.5 km radius and at least three detections. Clusters up to two days apart were joined into one fire if any of their hotspots were within 1.5 km. Chen et al. (2022) track Californian fires from the same 375 m detections in half-day steps, and Andela et al. (2019) map individual fires worldwide from 500 m burned area.
3. Inputs came from the first UTC day: hotspot count, extent, radiative power, brightness, satellite passes and share of night detections. Absolute latitude, month and NASA POWER weather were added, including rainfall over the previous 30 days.
4. The footprint used every day of the fire. The 10 km² threshold was chosen on 2023 and fixed before scoring 2024. Fires first detected in the first two or last 14 days of a year were excluded, because the yearly files could cut them short.
5. Class-balanced logistic regression and gradient boosting (Pedregosa et al., 2011) were tuned on 2023 with cross-validation grouped by month. 2024 was used only for testing.

<details>
<summary>Gas flares and industrial sites</summary>

A rule for static heat sources was tested on 3.84 million detections from 2024. It flagged clusters present on five consecutive days that moved less than 1 km and covered less than 2 km². Half of the flagged detections matched NASA's static-source label (precision 50%), and the rule found 18% of all labelled detections. Training therefore used NASA's vegetation label. Elvidge et al. (2013) separate flares from vegetation fires by temperature, using VIIRS bands that are not in the FIRMS files.

</details>

<details>
<summary>First version: five days in northern Australia</summary>

The [original tracker](https://ibaadgeo.github.io/wildfire-tracker/fires_map.html) grouped 10,058 detections from the 15th to the 19th of December 2026 into 309 fires. The largest was about 30 km southeast of Forsayth, Queensland, and grew from 7 km² to 90 km² in four days.

<img src="top5_fires.png" width="820" alt="Hotspots per day for the five largest fires in northern Australia, 15th to 19th of December 2026">

<sub>Data for the 19th are incomplete because the download was made during that day.</sub>

</details>

## Run it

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
python docs/readme_figures.py      # ranking and season charts on this page
python docs/map_tour.py            # animation of the live map (needs playwright and Edge)
python wildfires.py --area 129,-20,146,-10 --days 5   # the five-day tracker
```

No API key is needed. The five-day tracker also accepts `FIRMS_MAP_KEY`. The first weather download makes around 9,400 requests to NASA POWER and takes over an hour. Later runs use the cache in `data/`.

Results are in [metrics.json](results/metrics.json), [static_check.json](results/static_check.json), [gap_check.json](results/gap_check.json) and [live.json](results/live.json). 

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
