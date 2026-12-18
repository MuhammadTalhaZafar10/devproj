# Plan: second attempt to exceed the paper's performance-class F1

Date: 2026-12-18. Planner: Fable. Executor: Opus (high effort).

## 1. Goal and what "beat" means

Target numbers from Raymand et al. (2023), Table 3, performance class, 20 % test set:
Random Forest all features 0.604, selected features 0.616, best pipeline **0.622**.

Our state (`reports/cls_improvement.json`): V0 0.604 ± 0.015, V1 0.602, V2 0.601, V3 0.585.
All four first-round variants only changed the *model*. The inputs never changed: 66 simple
shape features. The paper used 221. So the untested lever is **information**, not tuning.

The claim rule is already published in our paper and must not move:
"Beats the paper only if the mean over seeds 0–4 exceeds 0.622 by more than one sd."
We additionally report the weaker fact "mean exceeds 0.622" when true, worded as such.

Caveat that must stay in any write-up: our cohort (1,470 vs 1,494 buildings) and our tercile
cutoffs are our own, because the paper publishes neither. A higher number is "exceeds the
published score under the same protocol", not a head-to-head win.

## 2. Hard rules (leakage guard)

1. No feature may use absolute kWh, floor area (`sqm`), or `eui_kwh_m2_yr`.
2. Every meter feature is computed on the series divided by its own mean, and a test asserts
   invariance to multiplying the series by a constant (as `backend/tests` does today).
3. **Forbidden backdoors**, even though they pass the invariance test: meter resolution or
   quantisation step relative to the mean, count of distinct values, any feature built from
   the raw value grid. These reveal absolute level.
4. Protocol is the paper's: stratified random 80/20 split, every choice (features kept,
   hyper-parameters, ensemble weights) made only inside 5-fold CV on the training 80 %.
5. All variants below are fixed now. Every one is reported, win or lose. No variant is added
   after seeing test scores; if an idea arises mid-run, record it as "not run".
6. Do not touch `backend/cls/features.py`, the served model, or `reports/cls_improvement.json`.
   New code goes in new files so the deployed app and its 48 tests are unaffected.

## 3. New information, in three tiers

**Tier A1: meter + weather, per building (same information set as the paper)**
New module `backend/cls/features_ext.py`, function `extended_features(x, stamps, temp)`:
- Temperature response on daily means of the normalised series: piecewise-linear change-point
  fit (heating slope, cooling slope, balance point, R²), Spearman correlation with temperature
  overall and per season, share of variance explained by temperature.
- Spectrum: share of power at 24 h, 12 h, 8 h, 168 h; spectral entropy.
- Daily-profile structure: k-means (k = 4, fixed seed) on normalised daily profiles fitted
  **per building**, giving cluster shares, share of "flat" days, mean within-cluster distance;
  day-to-day profile correlation; a discord score (mean distance of the 5 % most atypical days).
- Dynamics: mean absolute hourly ramp, max ramp quantiles, morning rise and evening fall times,
  variability of the daily peak hour, permutation entropy.
- Base load and duration curve: q01, q10, q90, q99 of the normalised series, base-to-peak ratio
  on working days vs weekends, holiday-like days share.
- Long-term: linear trend of monthly means, 2017/2016 ratio, seasonal amplitude,
  summer/winter ratio.
- Across-week stability: for the existing 54 weekly features, the median and IQR across the
  building's valid weeks (computed from the raw series, not from the 100k sample).

**Tier A2: A1 + site climate summaries from `weather.csv`**
Mean temperature, heating and cooling degree days (base 18 °C), annual temperature range.
These have 18 distinct values, so they act as a soft site identity. They are inside the
paper's information set (meter + weather) but must be reported as their own tier.

**Tier B: A2 + non-area metadata** (`metadata.csv`): `primaryspaceusage`, `yearbuilt`,
`numberoffloors`, with missing-value indicators. Never `sqm`. Disclosed as extra inputs.

## 4. Variants (all pre-specified)

| ID | Inputs | Model |
|----|--------|-------|
| V4 | 66 + A1 | paper-style Random Forest (`make_model("random_forest")`) |
| V5 | 66 + A1 | V4 with feature selection inside CV: rank by RF importance on the training fold, keep top k, k ∈ {20, 40, 80, all} chosen by inner 5-fold CV (mirrors the paper's selection step) |
| V6 | 66 + A1 | soft-vote of RF, ExtraTrees, LightGBM, XGBoost and scaled multinomial logistic regression, equal weights |
| V7 | 66 + A1 | stacking: out-of-fold class probabilities of the V6 members into a logistic meta-model |
| V8 | A2 | best of V4–V7 by **training-CV** score, per seed |
| V9 | B  | same model rule as V8 |

V4–V7 are the fair comparison. V8 and V9 are reported separately and labelled by tier.

## 5. Evaluation

Script `backend/scripts/run_cls_improve2.py`, output `reports/cls_improvement2.json`.

1. **Primary:** seeds 0–4, identical splits to round one, so V0 is the paired baseline.
   Report mean, sd, accuracy, per-seed F1, and the claim rule of section 1.
2. **Confirmation:** seeds 100–119 (20 more splits), V0 against each variant on the same
   splits. Report the mean paired difference with a bootstrap 95 % interval. Five splits with
   sd 0.015 cannot resolve a 0.02 gain; this step can.
3. **Block ablation:** training-CV F1 with each A1 feature block added alone to the 66,
   so the paper can say which information helped.
4. **Does the gain transfer?** Leave-one-site-out on the building table (18 folds) for V0 and
   for the best variant of each tier. Expectation to test, not assume: A2 and B gains shrink
   or vanish on unseen sites. Either result strengthens the paper's protocol-ladder argument.
5. **Level probe (diagnostic, not a gate):** grouped-CV R² of a regressor predicting
   log(mean kWh) from the 66 features and from 66 + A1. A sharp jump means a level backdoor
   slipped in; find and remove the feature before reporting.

## 6. Tests (write first)

`backend/tests/test_features_ext.py`:
- scale invariance: `extended_features(c * x)` equals `extended_features(x)` for c in {0.01, 1000};
- no NaN or inf on a series with 10 % missing hours and on a constant series;
- deterministic output for a fixed input;
- column names fixed and unique.
The existing 48 backend tests must still pass.

## 7. Compute budget

Machine: 4 CPU cores, 6 GB RAM, no GPU. Load `electricity.csv` once and cache the extended
building table to `data/processed/bdg2_cls_buildings_ext.parquet` (gitignored). Use `n_jobs ≤ 4`.
Run the script in the background with a log file. Target under 2 hours in total; if a step
would exceed that, cut the confirmation seeds to 10 and say so in the JSON.

## 8. Deliverables and stop conditions

- `backend/cls/features_ext.py`, `backend/tests/test_features_ext.py`,
  `backend/scripts/run_cls_improve2.py`, `reports/cls_improvement2.json`.
- A short report: table of V0, V4–V9 (mean ± sd, paired difference with interval), the block
  ablation, the site-holdout check, the level probe, and one plain sentence on whether the
  claim rule is met for the fair tier (V4–V7) and for each extra tier.
- Stop and report without changing anything else. Do **not** edit the paper, the README, the
  frontend, the served model or Git history, and do not push. The paper is updated in a later
  step, after the numbers are independently checked.

## 9. Honest expectation

Fair tier (V4–V7): plausible range 0.60–0.64; meeting the strict rule needs about 0.64.
Tiers A2 and B are likely higher under random splits because site context predicts intensity,
and likely not higher on unseen sites. A null result is a valid outcome and gets reported.
