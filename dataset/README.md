# Research dataset

This folder holds the dataset behind the project: a classification of buildings from the public **Building Data Genome Project 2 (BDG2)** into **Low / Medium / High** electricity intensity, using only the shape of hourly smart-meter readings. The full 100,000-row table and the raw meter files are too large to commit, so the repository carries the full building-level table, a 10,000-row sample of the building-week table, and a small catalogue the application uses.

## Source and licence

- Data: Building Data Genome Project 2, hourly meter readings for 2016-2017, with building metadata and site weather.
- Citation: Miller, C., Kathirgamanathan, A., Picchetti, B. et al. "The Building Data Genome Project 2, energy meter data from the ASHRAE Great Energy Predictor III competition." *Scientific Data* 7, 368 (2020). https://doi.org/10.1038/s41597-020-00712-x
- The raw files come from the Kaggle copy of BDG2 and are **not** redistributed here. The files in this folder are derived tables (shape features and rounded hourly values). The licence terms are those stated by the BDG2 authors in the paper's data-availability statement and the project repository; read them before reusing the data outside this coursework. They were not re-checked while this folder was generated.

## Files

| File | Rows | Columns | Size | What it is |
|---|---|---|---|---|
| `bdg2_buildings.csv` | 1,470 | 71 | 0.87 MB | The full building table: one row per building, features computed over 2016-2017. |
| `bdg2_building_weeks_sample.csv` | 10,000 | 59 | 4.8 MB | A random sample of the building-week table: one row per building-week, features computed over one 168-hour week. |
| `buildings_catalog.json` | 1,469 | 7 keys per entry | 1.8 MB | Compact JSON array used by the application: building metadata, class, and one sample week of hourly kWh. |
| `make_dataset_folder.py` | | | | Script that regenerates the three files above. |
| `DATA_DICTIONARY.md` | | | | Every column, with type, unit, meaning and formula. |

Column definitions are in [DATA_DICTIONARY.md](DATA_DICTIONARY.md).

### Why only a sample of the week table

The full building-week table has 100,000 rows x 59 columns (48.7 MB as Parquet, and larger as CSV). It is rebuilt from the raw data by the preprocessing commands below. It is not committed because of its size: the raw `electricity.csv` alone is 174 MB (over the 100 MB limit), and the table derived from it is large enough to bloat the repository. A reproducible sample is committed instead. The committed sample is `DataFrame.sample(n=10000, random_state=42)` of the 100,000-row table, sorted by `building_id` and `week_start`. It covers 1,464 of the 1,470 buildings and every week from 2016-01-01 to 2017-12-22. Floating-point values are written with 6 significant digits.

Class counts of the sample: Low 3,261, Medium 3,462, High 3,277. Class counts of the building table and the catalogue are below.

## Cohort rules

A building enters the cohort when all of the following hold (`backend/cls/data.py`):

1. It appears in both `electricity.csv` and `metadata.csv`.
2. At least 80 % of its hourly readings are present (negative readings count as missing).
3. Its mean hourly consumption is above zero.
4. Its floor area `sqm` is above zero.

This leaves **1,470 buildings** on 18 sites with 16 primary space uses.

For the building-week table, each building's series is cut into whole 168-hour weeks aligned to 2016-01-01 00:00 (104 weeks). A week is kept when at most 10 % of its hours are missing or negative and its mean is above zero. The kept weeks of all buildings are then sampled down to 100,000 rows (seed 42).

## Label

`eui_kwh_m2_yr` is the building's mean hourly electricity (kWh) x 8,760 / floor area (m2). The three classes are terciles of this value over the 1,470 buildings, 490 buildings each. The class cut-offs and the largest value of each class are in the data dictionary.

| Class | Buildings in `bdg2_buildings.csv` | Buildings in `buildings_catalog.json` |
|---|---|---|
| Low | 490 | 489 |
| Medium | 490 | 490 |
| High | 490 | 490 |

The catalogue has one building fewer than the table: `Bobcat_warehouse_Charlie` has no week in 2016-2017 with at most 10 % missing hours and a positive mean (about 90 % of its readings are zero), so it has no valid sample week and is left out.

## Catalogue sample weeks

Each entry in `buildings_catalog.json` has `sample_week`: 168 hourly kWh values starting at `week_start`. The target week is 2017-02-03 00:00 (a Friday, 57 whole weeks after 2016-01-01, so it lines up with the training weeks). A week is usable if at most 10 % of its hours are missing or negative and its mean is positive; unusable hours are written as `null`. If the target week is not usable for a building, the nearest usable whole week is used (ties go to the earlier week) and its own `week_start` is recorded. 1,444 of the 1,469 buildings use 2017-02-03; **25 use a fallback week**. No entry has more than 15 `null` values. kWh values are rounded to 3 decimals.

## Preprocessing pipeline

Run from the repository root with the project virtual environment.

1. Fetch the raw BDG2 files (needs Kaggle access) into `data/raw/`:
   `python -m backend.scripts.fetch_data`
2. Build the two processed tables `data/processed/bdg2_cls_buildings.parquet` and `data/processed/bdg2_cls_100k.parquet` (feature code in `backend/cls/features.py`, cohort and label code in `backend/cls/data.py`). This command builds them when they are missing or when `--rebuild` is given, and then also trains the models:
   `python -m backend.scripts.run_cls_reproduction --rebuild`
3. Write this folder from the processed tables and the raw files:
   `python dataset/make_dataset_folder.py`

Step 3 reads `electricity.csv` in chunks of four weeks, so it does not need the whole file in memory. It is deterministic: running it again gives the same files.

## Notes on the data

- All features are computed on the series divided by its own mean, so they describe the shape of consumption and not its size; this stops the features from leaking the label, which is per floor area.
- `eui_kwh_m2_yr` has a minimum of 0.000018 and 6 buildings are below 1 kWh/m2/yr: these are meters with almost no consumption but a positive mean. They are kept because they satisfy the cohort rules.
