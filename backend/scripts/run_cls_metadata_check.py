"""Which metadata column carries tier B's gain, and is 'number of floors' a floor-area proxy?

Cheap check added after review. One model (ExtraTrees, 500 trees, as in probe_cls_round3) on the
15 reporting splits (seeds 0-4 and 100-109), tier A2 against tier B with one metadata group removed,
plus a grouped-by-site probe of log floor area from the metadata columns.

    python -m backend.scripts.run_cls_metadata_check
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import ExtraTreesClassifier, RandomForestRegressor
from sklearn.metrics import f1_score, r2_score
from sklearn.model_selection import GroupKFold, cross_val_predict

from backend.cls import data as D
from backend.scripts.run_cls_improve2 import EXT_PATH, Tables

SEEDS = (0, 1, 2, 3, 4) + tuple(range(100, 110))
OUT = D.REPO_ROOT / "reports" / "cls_metadata_check.json"


def main():
    T = Tables()
    B = T.X["B"]
    floors = [c for c in B.columns if c.startswith("meta_numberoffloors")]
    year = [c for c in B.columns if c.startswith("meta_yearbuilt")]
    use = [c for c in B.columns if c.startswith("use_")]
    configs = {
        "A2 (no metadata)": T.X["A2"],
        "B (all metadata)": B,
        "B without floors": B.drop(columns=floors),
        "B without year built": B.drop(columns=year),
        "B without use type": B.drop(columns=use),
        "A2 + use type only": B.drop(columns=floors + year),
    }
    res = {k: [] for k in configs}
    for seed in SEEDS:
        tr, te = T.split(seed)
        for name, X in configs.items():
            X = X.fillna(X.iloc[tr].median())
            m = ExtraTreesClassifier(n_estimators=500, max_features=0.3, min_samples_leaf=2, n_jobs=4,
                                     random_state=seed).fit(X.iloc[tr], T.y[tr])
            res[name].append(float(f1_score(T.y[te], m.predict(X.iloc[te]), average="weighted")))
        print(seed, {k: round(v[-1], 3) for k, v in res.items()}, flush=True)
    base = np.array(res["A2 (no metadata)"])
    rows = []
    for name, v in res.items():
        v = np.array(v)
        rows.append({"config": name, "n_features": int(configs[name].shape[1]), "f1_mean": float(v.mean()),
                     "f1_sd": float(v.std()), "mean_paired_diff_vs_A2": float((v - base).mean()),
                     "splits_better_than_A2": int((v > base).sum()), "per_seed_f1": v.tolist()})
    E = pd.read_parquet(EXT_PATH)
    fl, lsqm = E["meta_numberoffloors"], pd.Series(T.probe["log_sqm"])
    ok = fl.notna().to_numpy()
    rho = spearmanr(fl[ok], lsqm[ok])
    probe = {}
    for name, X in {"metadata only (21 columns)": T.extra["meta"], "floors only": T.extra["meta"][floors],
                    "A2": T.X["A2"], "B": B}.items():
        X = X.fillna(X.median())
        p = cross_val_predict(RandomForestRegressor(200, max_features=0.3, min_samples_leaf=3, n_jobs=4,
                                                    random_state=0), X, lsqm, groups=T.site, cv=GroupKFold(6))
        probe[name] = float(r2_score(lsqm, p))
    out = {"method": "ExtraTreesClassifier(500 trees, max_features 0.3, leaf 2); 15 splits (seeds 0-4, 100-109); "
                     "population sd; added after review, not in the round-two plan",
           "rows": rows,
           "floors": {"n_buildings_with_floors": int(ok.sum()), "n_buildings": int(len(ok)),
                      "spearman_floors_vs_log_sqm": float(rho.statistic)},
           "log_sqm_probe_grouped_r2": probe}
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
    for r in rows:
        print(r["config"], r["n_features"], round(r["f1_mean"], 4), round(r["f1_sd"], 4),
              round(r["mean_paired_diff_vs_A2"], 4), r["splits_better_than_A2"])


if __name__ == "__main__":
    main()
