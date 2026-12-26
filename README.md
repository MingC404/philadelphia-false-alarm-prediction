# Philadelphia False Fire Alarm Prediction

[Read the English report](https://mingc404.github.io/philadelphia-false-alarm-prediction/fire-alarm.html) · [Quarto source](fire-alarm.qmd) · [Map](figures/false-alarm-map.png)

The analysis compares Stat360 category 7 with category 1. It trains on 2024 and tests on 2025. The map uses all tract-matched records. Model comparisons use the same complete cases.

## Reproduce

Use Python 3.12, R 4.5.2 (base packages) and Quarto 1.7.34. From the repository root, run the following in a Python virtual environment.

```sh
python -m pip install -r requirements.txt
python fetch.py
python prepare.py
Rscript --vanilla models.R
python interactive.py
quarto render fire-alarm.qmd
```

The first command after installation downloads [PFD records](https://services.arcgis.com/fLeGjb7u4uXqeF9q/ArcGIS/rest/services/stat360_fire_incidents/FeatureServer/0), [facilities](https://opendataphilly.org/datasets/fire-department-facilities/), 2023 TIGER/Line tracts, ACS 2019–2023 tables B01003, B02001, B15003, B19013 and B23025, and PHL observations from Iowa State. See [fetch.py](fetch.py) for exact endpoints. Downloads and row-level intermediates stay in the ignored .cache directory. Use a fresh checkout to refresh them.

The December 26, 2026 extract had 123,672 distinct incident IDs. The count check stops on changes in size. Live sources may also revise values. Verify the printed sample counts, scores and figure annotations before updating the narrative.

Run `interactive.py` before rendering. It builds four aggregate-only Quarto fragments under `.cache`. The mix and quarter charts count all category 1 and 7 incidents before spatial matching. The tract map uses point-in-polygon matches. The AUC chart uses the common 2025 holdout. Quarto embeds the charts and `charts.js` in the HTML. The earlier standalone PNGs can be regenerated separately with `python figures.py`.

The archived L&I snapshot is represented by [active.csv](active.csv), one aggregate per matched tract. To rebuild it, optionally set ALARM_DATA to a local directory containing the archived LI_BUILDING_FOOTPRINTS shapefile and BUILDING_CERT_SUMMARY.csv before running prepare.py. A current download cannot reproduce historical statuses. The public run uses the included aggregate by default.

## Original analysis audit

The original FINAL_1.qmd and rendered report used an extract spanning January 1, 2024 through October 6, 2025 (100,043 rows). The executable filter retained categories 1 and 7 only. The legacy AUCs of 0.554, 0.670 and 0.672 were in-sample. Only the full model also underwent random five-fold validation. This version replaces the same-day noon weather selection with a prior observation, preserves the three predictor sets and tests on a later year. The source directory contained presentation files and exported plots but no separate R script or standalone data dictionary. Category labels were checked against the actual fields and the city layer.

GitHub Pages serves the root of main. The report is fire-alarm.html.
