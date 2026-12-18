# Data dictionary

Three files. Hours follow the BDG2 timestamps. "Relative" means the quantity is computed on the series divided by its own mean (so 1.0 is average load and the value has no unit); this is how every feature is built, so no feature depends on the size of the building. In the building table the series is the whole of 2016-2017 (17,544 hours); in the building-week table it is one 168-hour week (Friday 00:00 to Thursday 23:00, aligned to 2016-01-01). Missing hours are replaced by the series mean before the features are computed.

## Label

`performance_class` is Low, Medium or High: terciles (33.3 % and 66.7 % quantiles) of `eui_kwh_m2_yr` over the 1,470 cohort buildings, 490 in each class. `eui_kwh_m2_yr` = mean hourly electricity (kWh, ignoring missing and negative readings) x 8,760 / floor area in m2.

| Class | Range of `eui_kwh_m2_yr` in the data (kWh/m2/yr) | Buildings |
|---|---|---|
| Low | 0.000018 to 77.7386 | 490 |
| Medium | 77.8158 to 158.3120 | 490 |
| High | 158.3229 to 4283.27 | 490 |

The largest value in Low is 77.7386 and the largest in Medium is 158.3120. The exact tercile cut-offs are 77.7900 (Low/Medium) and 158.3156 (Medium/High). The same label is attached to every week of a building.

## `bdg2_buildings.csv` (1,470 rows, 71 columns)

One row per building. 4 text columns, 67 numeric columns.

| Column | Type | Unit | Meaning |
|---|---|---|---|
| `building_id` | text | | BDG2 building name, unique. |
| `site_id` | text | | BDG2 site (campus or city) the building belongs to; 18 sites. |
| `primaryspaceusage` | text | | Primary space use from BDG2 metadata; 16 categories. |
| `eui_kwh_m2_yr` | number | kWh/m2/yr | Electricity use per floor area per year (see Label). Not a model input. |
| `performance_class` | text | | Label: `Low`, `Medium` or `High`. |
| `hour_00` ... `hour_23` (24 columns) | number | relative | Mean load at that hour of the day: the average of the relative series over all readings at that hour. |
| `dow_0` ... `dow_6` (7 columns) | number | relative | Mean load on that day of the week (0 = Monday, 6 = Sunday). |
| `weekend_ratio` | number | ratio | Mean load on Saturday and Sunday divided by mean load on Monday to Friday (1 when the weekday mean is zero). |
| `period_night` | number | relative | Mean load from 00:00 to 05:59. |
| `period_morning` | number | relative | Mean load from 06:00 to 11:59. |
| `period_afternoon` | number | relative | Mean load from 12:00 to 17:59. |
| `period_evening` | number | relative | Mean load from 18:00 to 23:59. |
| `cv` | number | relative | Coefficient of variation: standard deviation of the relative series (its mean is 1). |
| `skew` | number | | Skewness of the relative series. |
| `kurtosis` | number | | Excess kurtosis of the relative series. |
| `load_factor` | number | ratio | 1 / maximum of the relative series, i.e. mean load divided by peak load. |
| `min_max_ratio` | number | ratio | Minimum of the relative series divided by its maximum. |
| `q05`, `q25`, `q50`, `q75`, `q95` | number | relative | 5th, 25th, 50th, 75th and 95th percentile of the relative series. |
| `peak_hour` | number | hour (0-23) | Hour of day with the highest `hour_XX` value. |
| `trough_hour` | number | hour (0-23) | Hour of day with the lowest `hour_XX` value. |
| `daily_load_ratio_mean` | number | ratio | For each day, minimum divided by maximum of that day's 24 relative values; the mean over days. |
| `daily_load_ratio_std` | number | ratio | Standard deviation of the same daily ratio over days. |
| `acf_lag1` | number | correlation | Correlation between the relative series and itself shifted by 1 hour. |
| `acf_lag24` | number | correlation | Correlation between the relative series and itself shifted by 24 hours. |
| `zero_fraction` | number | share (0-1) | Share of valid (non-missing) readings that are exactly zero. |
| `temp_corr` | number | correlation | Correlation between the relative series and the hourly air temperature of the building's site (gaps in weather interpolated). |
| `month_01` ... `month_12` (12 columns) | number | relative | Mean load in that calendar month (1 = January). Building table only. |

## `bdg2_building_weeks_sample.csv` (10,000 rows, 59 columns)

One row per building-week, a random sample (seed 42) of the 100,000-row table. 5 text columns, 54 numeric columns: the same features as the building table except the 12 `month_XX` columns, computed over one 168-hour week (so `daily_load_ratio_*` use 7 days, each `hour_XX` is the mean of 7 values and each `dow_X` the mean of 24).

| Column | Type | Unit | Meaning |
|---|---|---|---|
| `building_id` | text | | As in the building table. |
| `site_id` | text | | As in the building table. |
| `primaryspaceusage` | text | | As in the building table. |
| `week_start` | text (date) | YYYY-MM-DD | First day of the week at 00:00; a Friday; one of the 104 weeks from 2016-01-01 to 2017-12-22 (steps of 7 days). |
| `performance_class` | text | | Label of the building (`Low`, `Medium`, `High`). |
| `hour_00` ... `hour_23` (24 columns) | number | relative | Mean load at that hour of the day within the week. |
| `dow_0` ... `dow_6` (7 columns) | number | relative | Mean load on that day of the week; the week starts on a Friday, so `dow_4` is that Friday. |
| `weekend_ratio`, `period_night`, `period_morning`, `period_afternoon`, `period_evening`, `cv`, `skew`, `kurtosis`, `load_factor`, `min_max_ratio`, `q05`, `q25`, `q50`, `q75`, `q95`, `peak_hour`, `trough_hour`, `daily_load_ratio_mean`, `daily_load_ratio_std`, `acf_lag1`, `acf_lag24`, `zero_fraction`, `temp_corr` | number | as in the building table | Same definitions as in the building table, applied to the 168-hour week. |

Only the 54 numeric columns are model inputs (`feature_columns` in `backend/cls/data.py`); the five text columns are identifiers and the label. A week is kept only if at most 10 % of its hours are missing or negative and its mean is positive.

## `buildings_catalog.json` (1,469 entries)

A JSON array without indentation, sorted by `building_id`. One object per building, with exactly these keys. `Bobcat_warehouse_Charlie` is absent because it has no usable week (see README).

| Key | Type | Unit | Meaning |
|---|---|---|---|
| `building_id` | string | | BDG2 building name. |
| `site_id` | string | | BDG2 site. |
| `primary_use` | string | | `primaryspaceusage` from the metadata, `"Unknown"` when missing (no building has a missing value in this release). |
| `sqm` | number | m2 | Gross floor area from the metadata, 1 decimal. |
| `performance_class` | string | | `Low`, `Medium` or `High`, equal to the building table. |
| `eui_kwh_m2_yr` | number | kWh/m2/yr | As in the building table, 1 decimal. |
| `sample_week.week_start` | string | YYYY-MM-DD | Start (00:00) of the sample week: 2017-02-03 for 1,444 buildings, otherwise the nearest usable week (25 buildings). |
| `sample_week.hourly_kwh` | array of 168 numbers or `null` | kWh per hour | Hourly electricity from `week_start`, rounded to 3 decimals; `null` marks a missing or negative reading (at most 15 per building, never more than 10 % of the week). |
