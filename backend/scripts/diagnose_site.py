"""Diagnose why the model fails on one held-out site (default: Gator).

Re-runs that site's leave-one-site-out fold of the protocol ladder (same 30,000-row sample, seed 42,
LightGBM, tercile cutoffs refit on the training buildings) and describes the site. Exploratory:
it describes what differs; it does not prove a cause. Writes reports/cls_site_diagnosis.json.

Usage:  python -m backend.scripts.diagnose_site [--site Gator]
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from backend.cls import data as D
from backend.cls.models import make_model
from backend.cls.novelty import building_level, tercile_labels

NAMES = {0: "Low", 1: "Medium", 2: "High"}
FEATURES_COMPARED = ["load_factor", "cv", "acf_lag24", "temp_corr", "zero_fraction"]
FLAT_ACF_MAX = 0.3  # pre-set rule: "no daily rhythm" = lag-24 autocorrelation below 0.3


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", default="Gator")
    site = parser.parse_args().site

    B = pd.read_parquet(D.PROCESSED_DIR / "bdg2_cls_100k.parquet").sample(n=30_000, random_state=42).reset_index(drop=True)
    A = pd.read_parquet(D.PROCESSED_DIR / "bdg2_cls_buildings.parquet")
    eui = A.set_index("building_id")["eui_kwh_m2_yr"]
    feats = D.feature_columns(B)
    B["eui"] = B["building_id"].map(eui)
    test, train = B[B.site_id == site], B[B.site_id != site]
    if test.empty:
        raise SystemExit(f"no rows for site {site}")

    tr_eui = train.drop_duplicates("building_id").set_index("building_id")["eui"].dropna()
    cuts = np.quantile(tr_eui, [1 / 3, 2 / 3])
    y_tr = tercile_labels(tr_eui, train["eui"])
    y_te = tercile_labels(tr_eui, test["eui"])
    model = make_model("lightgbm").fit(train[feats], y_tr)
    proba = model.predict_proba(test[feats])
    yb = pd.Series(y_te).groupby(test["building_id"].to_numpy()).first()
    yt, yp = building_level(test, proba, yb)
    confusion = pd.crosstab(pd.Series(yt, name="true"), pd.Series(yp, name="pred")).reindex(
        index=[0, 1, 2], columns=[0, 1, 2], fill_value=0
    )

    buildings = test.drop_duplicates("building_id")
    true_mix = pd.Series(tercile_labels(tr_eui, buildings["eui"])).map(NAMES).value_counts()
    compare = {
        k: {"site_median": float(test[k].median()), "other_sites_median": float(train[k].median())}
        for k in FEATURES_COMPARED
    }

    # Exploratory mechanism check at the level the model works on: weeks (rows of the 30,000-row sample).
    # Whole-cohort terciles (the table label). "No daily rhythm" is fixed in advance as acf_lag24 < FLAT_ACF_MAX.
    flat = B["acf_lag24"] < FLAT_ACF_MAX
    inside = B["site_id"] == site
    def mix(mask):
        sub = B.loc[mask, "performance_class"]
        return {"weeks": int(len(sub)), "buildings": int(B.loc[mask, "building_id"].nunique()),
                **{c: round(float((sub == c).mean()), 3) for c in D.CLASSES}}

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "site": site,
        "buildings_in_site_sample": int(buildings["building_id"].nunique()),
        "fold_cutoffs_kwh_m2_yr": [float(c) for c in cuts],
        "site_true_class_counts": {k: int(v) for k, v in true_mix.items()},
        "site_use_types": {k: int(v) for k, v in buildings["primaryspaceusage"].value_counts().head(5).items()},
        "site_median_eui": float(A.loc[A["site_id"] == site, "eui_kwh_m2_yr"].median()),
        "cohort_median_eui": float(A["eui_kwh_m2_yr"].median()),
        "building_level_accuracy": float((yt == yp).mean()),
        "predicted_class_counts": {NAMES[k]: int(v) for k, v in pd.Series(yp).value_counts().items()},
        "confusion_true_by_predicted": {NAMES[i]: {NAMES[j]: int(confusion.loc[i, j]) for j in range(3)} for i in range(3)},
        "feature_medians": compare,
        "no_daily_rhythm_rule": f"week-level acf_lag24 < {FLAT_ACF_MAX}; class = whole-cohort tercile of the week's building",
        "site_weeks_in_sample": int(inside.sum()),
        "share_weeks_no_daily_rhythm_site": round(float(flat[inside].mean()), 3),
        "share_weeks_no_daily_rhythm_other_sites": round(float(flat[~inside].mean()), 3),
        "class_mix_no_daily_rhythm_other_sites": mix(flat & ~inside),
        "class_mix_no_daily_rhythm_in_site": mix(flat & inside),
        "class_mix_daily_rhythm_other_sites": mix(~flat & ~inside),
        "caveat": "Exploratory description of one site. It shows what differs, not why; no cause was tested.",
    }
    (D.REPO_ROOT / "reports" / "cls_site_diagnosis.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({k: result[k] for k in (
        "site_true_class_counts", "predicted_class_counts", "building_level_accuracy",
        "class_mix_no_daily_rhythm_other_sites", "class_mix_no_daily_rhythm_in_site",
        "class_mix_daily_rhythm_other_sites")}, indent=1))


if __name__ == "__main__":
    main()
