"""Round-three exploration, on DEV seeds only (200+; never used for any reported number).

Question: on the same features, do (a) bigger forests, (b) regressors trained on the continuous
target (log kWh/m2/yr of the TRAINING buildings only) and (c) stacking the two beat the round-two
recipes? The test buildings' energy value is never used. Nothing here is a reported result;
it only decides which single recipe round three will run on the reporting seeds.

    python -m backend.scripts.probe_cls_round3 200-211
"""
from __future__ import annotations

import json
import os
import sys
import time
import warnings

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.ensemble import (ExtraTreesClassifier, ExtraTreesRegressor, RandomForestClassifier,
                              RandomForestRegressor)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from backend.cls import data as D
from backend.scripts.run_cls_improve2 import Tables, rf

warnings.filterwarnings("ignore")
OUT = D.REPO_ROOT / "reports" / "improve3_probe.jsonl"
TIERS = ("A1", "B")


def f1w(y, p):
    return float(f1_score(y, p, average="weighted"))


def classifiers(seed):
    return {
        "rf": RandomForestClassifier(n_estimators=500, criterion="entropy", max_features=0.2, min_samples_leaf=3,
                                     min_samples_split=9, n_jobs=1, random_state=seed),
        "et": ExtraTreesClassifier(n_estimators=500, max_features=0.3, min_samples_leaf=2, n_jobs=1,
                                   random_state=seed),
        "lgbm": LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=15, colsample_bytree=0.5,
                               subsample=0.8, subsample_freq=1, n_jobs=1, random_state=seed, verbose=-1),
    }


def regressors(seed):
    return {
        "lgbm_reg": LGBMRegressor(n_estimators=400, learning_rate=0.03, num_leaves=15, colsample_bytree=0.5,
                                  subsample=0.8, subsample_freq=1, min_child_samples=10, n_jobs=1,
                                  random_state=seed, verbose=-1),
        "rf_reg": RandomForestRegressor(n_estimators=300, max_features=0.3, min_samples_leaf=3, n_jobs=1,
                                        random_state=seed),
        "et_reg": ExtraTreesRegressor(n_estimators=300, max_features=0.3, min_samples_leaf=2, n_jobs=1,
                                      random_state=seed),
    }


def tune_cuts(pred, y):
    """Two cut points on the out-of-fold regression prediction that maximise weighted F1 (train only)."""
    grid = np.quantile(pred, np.linspace(0.15, 0.85, 36))
    best, cuts = -1.0, (grid[9], grid[26])
    for i, a in enumerate(grid):
        for b in grid[i + 1:]:
            s = f1w(y, np.digitize(pred, [a, b]))
            if s > best:
                best, cuts = s, (a, b)
    return list(cuts)


def meta():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))


def one(T, z, seed, tier):
    t0 = time.time()
    y = T.y
    tr, te = T.split(seed)
    X = T.X[tier]
    X = X.fillna(X.iloc[tr].median())
    Xtr, Xte, ytr, yte, ztr = X.iloc[tr], X.iloc[te], y[tr], y[te], z[tr]
    folds = list(StratifiedKFold(5, shuffle=True, random_state=seed).split(Xtr, ytr))
    row = {"seed": seed, "tier": tier}

    row["rf100_cls"] = f1w(yte, rf(seed).fit(Xtr, ytr).predict(Xte))  # round-two V4 recipe

    oof_c, te_c = {}, {}
    for name in classifiers(seed):
        o = np.zeros((len(tr), 3))
        for a, b in folds:
            o[b] = classifiers(seed)[name].fit(Xtr.iloc[a], ytr[a]).predict_proba(Xtr.iloc[b])
        oof_c[name] = o
        te_c[name] = classifiers(seed)[name].fit(Xtr, ytr).predict_proba(Xte)
        row[name + "_cls"] = f1w(yte, te_c[name].argmax(1))
    oof_r, te_r = {}, {}
    for name in regressors(seed):
        o = np.zeros(len(tr))
        for a, b in folds:
            o[b] = regressors(seed)[name].fit(Xtr.iloc[a], ztr[a]).predict(Xtr.iloc[b])
        oof_r[name] = o
        te_r[name] = regressors(seed)[name].fit(Xtr, ztr).predict(Xte)
        row[name + "_tuned"] = f1w(yte, np.digitize(te_r[name], tune_cuts(o, ytr)))

    row["vote_cls"] = f1w(yte, sum(te_c.values()).argmax(1))
    ravg_o, ravg_t = np.mean(list(oof_r.values()), 0), np.mean(list(te_r.values()), 0)
    row["reg_avg_tuned"] = f1w(yte, np.digitize(ravg_t, tune_cuts(ravg_o, ytr)))

    Mc_o, Mc_t = np.hstack(list(oof_c.values())), np.hstack(list(te_c.values()))
    Mr_o, Mr_t = np.column_stack(list(oof_r.values())), np.column_stack(list(te_r.values()))
    row["stack_cls"] = f1w(yte, meta().fit(Mc_o, ytr).predict(Mc_t))
    row["stack_reg"] = f1w(yte, meta().fit(Mr_o, ytr).predict(Mr_t))
    row["stack_all"] = f1w(yte, meta().fit(np.hstack([Mc_o, Mr_o]), ytr).predict(np.hstack([Mc_t, Mr_t])))
    # training-CV score of each recipe (what a per-seed selection rule would see)
    row["cv_vote_cls"] = f1w(ytr, sum(oof_c.values()).argmax(1))
    row["cv_reg_avg"] = f1w(ytr, np.digitize(ravg_o, tune_cuts(ravg_o, ytr)))
    row["seconds"] = round(time.time() - t0, 1)
    with open(OUT, "a") as fh:
        fh.write(json.dumps(row) + "\n")
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}), flush=True)
    return row


def main():
    a, b = (sys.argv[1] if len(sys.argv) > 1 else "200-211").split("-")
    seeds = range(int(a), int(b) + 1)
    T = Tables()
    A = pd.read_parquet(D.PROCESSED_DIR / "bdg2_cls_buildings.parquet")
    z = np.log(A["eui_kwh_m2_yr"].to_numpy())
    rows = Parallel(n_jobs=4)(delayed(one)(T, z, s, t) for s in seeds for t in TIERS)
    df = pd.DataFrame(rows).drop(columns=["seed", "seconds"])
    print("\nMEAN over dev seeds\n" + df.groupby("tier").mean().T.round(4).to_string())
    print("\nSD\n" + df.groupby("tier").std(ddof=0).T.round(4).to_string())


if __name__ == "__main__":
    main()
