"""Second attempt to exceed the paper's performance-class F1: add information, not model tuning.

Plan: docs/superpowers/plans/2026-12-18-beat-paper-attempt.md (variants fixed in advance).

Tiers (inputs):
  base  the 66 scale-free features of the existing building table (V0)
  A1    base + extended meter/weather features (backend/cls/features_ext.py)
  A2    A1 + four site-climate summaries from weather.csv (soft site identity)
  B     A2 + non-area metadata: primaryspaceusage, yearbuilt, numberoffloors (+ missing flags)
Variants:
  V0  paper-style Random Forest on base                (round-one reproduction, paired baseline)
  V4  paper-style Random Forest on A1
  V5  V4 with top-k selection by RF importance, k in {20, 40, 80, all} chosen by inner 5-fold CV
  V6  equal-weight soft vote of RF, ExtraTrees, LightGBM, XGBoost, scaled logistic regression on A1
  V7  stacking: out-of-fold probabilities of the V6 members into a logistic meta-model, on A1
  V8  on A2, whichever of V4-V7 has the best training-CV F1, chosen per seed
  V9  on B, same rule as V8
Nothing uses absolute kWh, floor area or the label's numerator/denominator as an input.

Work is split into tasks (one primary seed, one confirmation seed, one ablation seed, one probe
configuration, one leave-one-site-out fold) run by 4 single-threaded worker processes. Every
finished task is written to reports/cls_improvement2.partial.json at once; a restart skips the
tasks already there, so an interrupted run resumes. The final JSON is assembled at the end.

Usage:
  python -m backend.scripts.run_cls_improve2 --build      # cache the extended table (once)
  python -m backend.scripts.run_cls_improve2              # run / resume everything
  python -m backend.scripts.run_cls_improve2 --smoke      # tiny end-to-end check, scratch output
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import time
import warnings
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import ExtraTreesClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, r2_score
from sklearn.model_selection import (GroupKFold, KFold, LeaveOneGroupOut, StratifiedKFold,
                                     cross_val_predict, train_test_split)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from backend.cls import data as D
from backend.cls.features_ext import BLOCKS, extended_features
from backend.cls.models import make_model


def _quiet() -> None:
    warnings.filterwarnings("ignore", category=UserWarning)
    warnings.filterwarnings("ignore", category=FutureWarning)
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    from sklearn.exceptions import ConvergenceWarning
    warnings.filterwarnings("ignore", category=ConvergenceWarning)


_quiet()

SEEDS = (0, 1, 2, 3, 4)
# Plan section 2 asks for 20 (100-119); section 7 says cut to 10 when the budget would be
# exceeded. Measured cost on this machine (4 slow cores) puts 20 seeds well past 2 hours.
CONFIRM_SEEDS = tuple(range(100, 110))
PAPER = {"rf_all_features_f1": 0.604, "rf_selected_f1": 0.616, "best_pipeline_f1": 0.622}
ROUND_ONE_V0 = [0.6020660119524525, 0.606949950263632, 0.6296660508174902, 0.5996747187116729, 0.5818574596467311]
TARGET = 0.622
EXT_PATH = D.PROCESSED_DIR / "bdg2_cls_buildings_ext.parquet"
OUT_PATH = D.REPO_ROOT / "reports" / "cls_improvement2.json"
PARTIAL_PATH = D.REPO_ROOT / "reports" / "cls_improvement2.partial.json"
WORKERS = 4
NJ = 1  # threads per model inside a worker; 4 single-threaded workers beat 1 four-threaded fit here
FAMILY = ("V4", "V5", "V6", "V7")
V5_KS = (20, 40, 80, None)  # None = all features
MEMBER_NAMES = ("rf", "et", "lgbm", "xgb", "lr")
# Member settings fixed before any run, for compute: make_model's LightGBM/XGBoost took
# 19 s / 26 s per single-thread fit on 1,176 x 215; these take about 3 s / 2 s.
MEMBER_SETTINGS = {
    "rf": "make_model('random_forest') = paper Appendix B.2 (100 trees, entropy, max_features 0.2, leaf 3, split 9)",
    "et": "ExtraTreesClassifier(n_estimators=300), other parameters default",
    "lgbm": "LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=15, colsample_bytree=0.5, subsample=0.8, subsample_freq=1)",
    "xgb": "XGBClassifier(n_estimators=200, learning_rate=0.05, max_depth=4, colsample_bytree=0.5, subsample=0.8, tree_method='hist', max_bin=64)",
    "lr": "median imputer + StandardScaler + LogisticRegression(C=1, lbfgs, multinomial, max_iter=5000)",
    "meta": "LogisticRegression(C=1, max_iter=5000) on the 15 out-of-fold member probabilities",
}
LABELS = {
    "V0": "paper-style Random Forest, 66 scale-free features (round-one reproduction)",
    "V4": "paper-style Random Forest, 66 + A1",
    "V5": "V4 + top-k RF-importance selection inside CV, k in {20, 40, 80, all}",
    "V6": "soft vote RF + ExtraTrees + LightGBM + XGBoost + scaled logistic, 66 + A1",
    "V7": "stacking of the V6 members into a logistic meta-model, 66 + A1",
    "V8": "tier A2 (A1 + site climate), best of V4-V7 by training CV per seed",
    "V9": "tier B (A2 + use type, year built, floors), best of V4-V7 by training CV per seed",
}


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def f1w(y, p) -> float:
    return float(f1_score(y, p, average="weighted", zero_division=0))


# --------------------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------------------
def _site_climate(stamps: pd.DatetimeIndex, temps: dict[str, np.ndarray]) -> pd.DataFrame:
    rows = []
    n_years = len(stamps) / 8760.0
    for site, t in temps.items():
        days = t[: (len(t) // 24) * 24].reshape(-1, 24).mean(axis=1)
        monthly = pd.Series(t, index=stamps).groupby(stamps.month).mean()
        rows.append({
            "site_id": site,
            "clim_mean_temp": float(t.mean()),
            "clim_hdd18_per_yr": float(np.maximum(18.0 - days, 0).sum() / n_years),
            "clim_cdd18_per_yr": float(np.maximum(days - 18.0, 0).sum() / n_years),
            "clim_annual_range": float(monthly.max() - monthly.min()),
        })
    return pd.DataFrame(rows)


def build_ext() -> None:
    t0 = time.time()
    base = pd.read_parquet(D.PROCESSED_DIR / "bdg2_cls_buildings.parquet")
    elec, meta, weather = D.load_raw()
    log(f"raw loaded in {time.time() - t0:.0f}s")
    cohort, _ = D.assign_classes(D.select_cohort(elec, meta))
    if list(cohort["building_id"]) != list(base["building_id"]):
        raise RuntimeError("cohort differs from the round-one building table")
    if list(cohort["performance_class"]) != list(base["performance_class"]):
        raise RuntimeError("labels differ from the round-one building table")
    stamps = pd.DatetimeIndex(elec["timestamp"])
    usable = (len(stamps) // 24) * 24
    temps = D._site_temperature(elec, weather)
    ids = list(cohort["building_id"])
    x = elec[ids].to_numpy(dtype=np.float64)[:usable].T.copy()
    del elec
    x[x < 0] = np.nan
    temp = np.stack([temps[s][:usable] for s in cohort["site_id"]])
    chunks = []
    for start in range(0, len(ids), 100):
        chunks.append(extended_features(x[start:start + 100], stamps[:usable], temp[start:start + 100]))
        log(f"extended features {min(start + 100, len(ids))}/{len(ids)}")
    ext = pd.concat(chunks, ignore_index=True)
    clim = _site_climate(stamps[:usable], {s: v[:usable] for s, v in temps.items()})
    out = pd.concat([cohort[["building_id", "site_id"]].reset_index(drop=True), ext], axis=1)
    out = out.merge(clim, on="site_id", how="left")
    m = meta.set_index("building_id")
    out["meta_yearbuilt"] = m.loc[ids, "yearbuilt"].to_numpy(dtype=float)
    out["meta_numberoffloors"] = m.loc[ids, "numberoffloors"].to_numpy(dtype=float)
    # probe targets only, never inputs
    out["probe_log_mean_kwh"] = np.log(cohort["mean_kwh"].to_numpy())
    out["probe_log_sqm"] = np.log(cohort["sqm"].to_numpy())
    out.to_parquet(EXT_PATH)
    log(f"wrote {EXT_PATH} {out.shape} in {time.time() - t0:.0f}s")


class Tables:
    def __init__(self, smoke: bool = False) -> None:
        A = pd.read_parquet(D.PROCESSED_DIR / "bdg2_cls_buildings.parquet")
        E = pd.read_parquet(EXT_PATH)
        if list(A["building_id"]) != list(E["building_id"]):
            raise RuntimeError("extended table is not row-aligned with the building table")
        if smoke:  # 300 buildings, only to exercise the code path
            keep = np.sort(np.random.default_rng(0).choice(len(A), 300, replace=False))
            A, E = A.iloc[keep].reset_index(drop=True), E.iloc[keep].reset_index(drop=True)
        self.base_cols = D.feature_columns(A)
        self.a1_cols = [c for c in E.columns if any(c.startswith(p) for p in BLOCKS.values())]
        self.clim_cols = [c for c in E.columns if c.startswith("clim_")]
        forbidden = {"eui_kwh_m2_yr", "sqm", "mean_kwh", "probe_log_mean_kwh", "probe_log_sqm"}
        assert not forbidden & set(self.base_cols + self.a1_cols + self.clim_cols)
        assert len(self.base_cols) == 66
        self.y = A["performance_class"].map({c: i for i, c in enumerate(D.CLASSES)}).to_numpy()
        self.site = A["site_id"].to_numpy()
        self.base = A[self.base_cols].reset_index(drop=True)
        a1, clim = E[self.a1_cols], E[self.clim_cols]
        use = pd.get_dummies(A["primaryspaceusage"], prefix="use", dummy_na=True).astype(float)
        meta = pd.DataFrame({
            "meta_yearbuilt": E["meta_yearbuilt"],
            "meta_yearbuilt_missing": E["meta_yearbuilt"].isna().astype(float),
            "meta_numberoffloors": E["meta_numberoffloors"],
            "meta_numberoffloors_missing": E["meta_numberoffloors"].isna().astype(float),
        })
        self.X = {
            "base": self.base,
            "A1": pd.concat([self.base, a1], axis=1),
            "A2": pd.concat([self.base, a1, clim], axis=1),
            "B": pd.concat([self.base, a1, clim, use, meta], axis=1),
        }
        self.extra = {"clim": clim, "meta": pd.concat([use, meta], axis=1), "a1": a1}
        self.probe = {"log_mean_kwh": E["probe_log_mean_kwh"].to_numpy(),
                      "log_sqm": E["probe_log_sqm"].to_numpy()}

    def split(self, seed: int):
        idx = np.arange(len(self.y))
        return train_test_split(idx, test_size=0.2, stratify=self.y, random_state=seed)

    def block(self, name: str) -> pd.DataFrame:
        a1 = self.extra["a1"]
        return a1[[c for c in a1.columns if c.startswith(BLOCKS[name])]]


# --------------------------------------------------------------------------------------
# models
# --------------------------------------------------------------------------------------
def rf(seed: int):
    return make_model("random_forest", seed=seed, n_jobs=NJ)


def members(seed: int):
    return [
        ("rf", rf(seed)),
        ("et", ExtraTreesClassifier(n_estimators=300, n_jobs=NJ, random_state=seed)),
        ("lgbm", LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=15, colsample_bytree=0.5,
                                subsample=0.8, subsample_freq=1, n_jobs=NJ, random_state=seed, verbose=-1)),
        ("xgb", XGBClassifier(n_estimators=200, learning_rate=0.05, max_depth=4, colsample_bytree=0.5,
                              subsample=0.8, tree_method="hist", max_bin=64, n_jobs=NJ, random_state=seed)),
        ("lr", make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                             LogisticRegression(max_iter=5000))),
    ]


def fit_members(X, y, seed):
    return [m.fit(X, y) for _, m in members(seed)]


def member_proba(fitted, X) -> np.ndarray:
    return np.stack([m.predict_proba(X) for m in fitted], axis=1)  # (n, members, classes)


def oof_member_proba(X, y, folds, seed) -> np.ndarray:
    out = np.zeros((len(y), len(MEMBER_NAMES), 3))
    for a, b in folds:
        out[b] = member_proba(fit_members(X.iloc[a], y[a], seed), X.iloc[b])
    return out


def meta_model():
    return LogisticRegression(max_iter=5000)


def kfolds(y, seed):
    return list(StratifiedKFold(5, shuffle=True, random_state=seed).split(np.zeros(len(y)), y))


def v5_fit(X, y, seed, folds):
    """Rank by RF importance on each inner training fold, pick k by inner CV, refit on all of X."""
    scores = {k: [] for k in V5_KS}
    for a, b in folds:
        m_all = rf(seed).fit(X.iloc[a], y[a])
        order = np.argsort(-m_all.feature_importances_, kind="stable")
        scores[None].append(f1w(y[b], m_all.predict(X.iloc[b])))
        for k in V5_KS[:-1]:
            cols = X.columns[order[: min(k, X.shape[1])]]
            m = rf(seed).fit(X.iloc[a][cols], y[a])
            scores[k].append(f1w(y[b], m.predict(X.iloc[b][cols])))
    means = {str(k): float(np.mean(v)) for k, v in scores.items()}
    best = max(V5_KS, key=lambda k: (means[str(k)], -V5_KS.index(k)))  # ties -> smaller k
    m_all = rf(seed).fit(X, y)
    if best is None:
        return m_all, list(X.columns), "all", means
    order = np.argsort(-m_all.feature_importances_, kind="stable")
    cols = list(X.columns[order[:best]])
    return rf(seed).fit(X[cols], y), cols, best, means


def family_eval(X, y, tr, te, seed, with_cv: bool):
    """Test predictions of V4-V7 on one tier, optionally their training-CV F1 for model choice.

    Training CV: V4 and V6 from the members' out-of-fold probabilities; V7 by level-1 CV of
    the meta-model on those out-of-fold probabilities (members are not re-nested); V5 fully
    nested (its k-selection is re-run inside every outer fold).
    """
    Xtr, ytr, Xte = X.iloc[tr].reset_index(drop=True), y[tr], X.iloc[te]
    folds = kfolds(ytr, seed)
    oof = oof_member_proba(Xtr, ytr, folds, seed)
    pte = member_proba(fit_members(Xtr, ytr, seed), Xte)
    meta = meta_model().fit(oof.reshape(len(ytr), -1), ytr)
    preds = {
        "V4": pte[:, 0].argmax(axis=1),
        "V6": pte.mean(axis=1).argmax(axis=1),
        "V7": meta.predict(pte.reshape(len(te), -1)),
    }
    v5, cols, k, v5_inner = v5_fit(Xtr, ytr, seed, folds)
    preds["V5"] = v5.predict(Xte[cols])
    info = {"v5_k": k, "v5_inner_cv": v5_inner}
    if with_cv:
        cv = {
            "V4": f1w(ytr, oof[:, 0].argmax(axis=1)),
            "V6": f1w(ytr, oof.mean(axis=1).argmax(axis=1)),
            "V7": f1w(ytr, cross_val_predict(meta_model(), oof.reshape(len(ytr), -1), ytr, cv=folds)),
        }
        p5 = np.zeros(len(ytr), dtype=int)
        for a, b in folds:
            Xa = Xtr.iloc[a].reset_index(drop=True)
            m, c, _, _ = v5_fit(Xa, ytr[a], seed, kfolds(ytr[a], seed))
            p5[b] = m.predict(Xtr.iloc[b][c])
        cv["V5"] = f1w(ytr, p5)
        info["cv"] = cv
        info["choice"] = max(FAMILY, key=lambda v: (cv[v], -FAMILY.index(v)))
        info["member_oof_f1"] = {n: f1w(ytr, oof[:, i].argmax(axis=1)) for i, n in enumerate(MEMBER_NAMES)}
    return preds, info


def predict_variant(variant, X, y, tr, te, seed):
    """Fit one rule on rows ``tr`` and predict rows ``te`` (used by leave-one-site-out)."""
    Xtr, ytr, Xte = X.iloc[tr].reset_index(drop=True), y[tr], X.iloc[te]
    if variant in ("V0", "V4"):
        return rf(seed).fit(Xtr, ytr).predict(Xte)
    folds = kfolds(ytr, seed)
    if variant == "V5":
        m, cols, _, _ = v5_fit(Xtr, ytr, seed, folds)
        return m.predict(Xte[cols])
    pte = member_proba(fit_members(Xtr, ytr, seed), Xte)
    if variant == "V6":
        return pte.mean(axis=1).argmax(axis=1)
    oof = oof_member_proba(Xtr, ytr, folds, seed)
    return meta_model().fit(oof.reshape(len(ytr), -1), ytr).predict(pte.reshape(len(te), -1))


# --------------------------------------------------------------------------------------
# tasks (run inside worker processes)
# --------------------------------------------------------------------------------------
_T: Tables | None = None
_PARTIAL: Path = PARTIAL_PATH


def _init_worker(smoke: bool, partial_path: str) -> None:
    global _T, _PARTIAL
    _quiet()
    _T = Tables(smoke=smoke)
    _PARTIAL = Path(partial_path)


def task_tier(seed: int, tier: str, with_cv: bool) -> dict:
    """One seed, one tier. A1 gives V0 and V4-V7; A2 gives V8; B gives V9."""
    T = _T
    t0 = time.time()
    tr, te = T.split(seed)
    y = T.y
    res = {"f1": {}, "acc": {}}

    def put(v, p):
        res["f1"][v] = f1w(y[te], p)
        res["acc"][v] = float(accuracy_score(y[te], p))

    preds, info = family_eval(T.X[tier], y, tr, te, seed, with_cv=with_cv)
    if tier == "A1":
        put("V0", rf(seed).fit(T.base.iloc[tr], y[tr]).predict(T.base.iloc[te]))
        for v in FAMILY:
            put(v, preds[v])
    else:
        put("V8" if tier == "A2" else "V9", preds[info["choice"]])
        info["test_f1_all_rules"] = {k: f1w(y[te], p) for k, p in preds.items()}
    res["info"] = info
    res["seconds"] = round(time.time() - t0, 1)
    return res


def seed_record(partial: dict, kind: str, seed: int) -> dict:
    rec = {"seed": seed, "f1": {}, "acc": {}, "info": {}, "seconds": 0.0}
    for tier in ("A1", "A2", "B"):
        part = partial[f"{kind}:{seed}:{tier}"]
        rec["f1"].update(part["f1"])
        rec["acc"].update(part["acc"])
        rec["info"][tier] = part["info"]
        rec["seconds"] += part["seconds"]
    return rec


def _cv_rf(X, y, tr, seed) -> float:
    Xtr, ytr = X.iloc[tr].reset_index(drop=True), y[tr]
    p = np.zeros(len(ytr), dtype=int)
    for a, b in kfolds(ytr, seed):
        p[b] = rf(seed).fit(Xtr.iloc[a], ytr[a]).predict(Xtr.iloc[b])
    return f1w(ytr, p)


def ablation_configs(T: Tables) -> dict:
    configs = {"base (66)": T.base}
    for block in BLOCKS:
        configs[f"base + {block}"] = pd.concat([T.base, T.block(block)], axis=1)
    configs["base + all A1"] = T.X["A1"]
    configs["base + site climate (A2 only, not A1)"] = pd.concat([T.base, T.extra["clim"]], axis=1)
    configs["base + metadata (B only, not A1)"] = pd.concat([T.base, T.extra["meta"]], axis=1)
    return configs


def task_ablation(seed: int) -> dict:
    tr, _ = _T.split(seed)
    return {k: {"cv_f1": _cv_rf(X, _T.y, tr, seed), "n_features": int(X.shape[1])}
            for k, X in ablation_configs(_T).items()}


def probe_configs(T: Tables) -> dict:
    configs = {"base (66)": T.base, "base + all A1": T.X["A1"]}
    for block in BLOCKS:
        configs[f"base + {block}"] = pd.concat([T.base, T.block(block)], axis=1)
    return configs


def task_probe(target: str, config: str) -> dict:
    T = _T
    X, yv = probe_configs(T)[config], T.probe[target]

    def reg():
        return RandomForestRegressor(n_estimators=200, max_features=0.3, min_samples_leaf=3,
                                     n_jobs=NJ, random_state=0)

    p = np.zeros(len(yv))
    for a, b in GroupKFold(6).split(X, yv, T.site):
        p[b] = reg().fit(X.iloc[a], yv[a]).predict(X.iloc[b])
    row = {"target": target, "config": config, "grouped_r2": float(r2_score(yv, p))}
    if config in ("base (66)", "base + all A1"):
        p = np.zeros(len(yv))
        for a, b in KFold(5, shuffle=True, random_state=0).split(X):
            p[b] = reg().fit(X.iloc[a], yv[a]).predict(X.iloc[b])
        row["random_r2"] = float(r2_score(yv, p))
    return row


def task_loso(tier: str, variant: str, site: str) -> dict:
    T = _T
    te = np.where(T.site == site)[0]
    tr = np.where(T.site != site)[0]
    pred = predict_variant(variant, T.X[tier], T.y, tr, te, seed=0)
    return {"idx": te.tolist(), "pred": [int(v) for v in pred]}


def _checkpoint(key: str, out) -> None:
    """Merge one finished task into the partial file under an exclusive lock (called by workers,
    so finished work survives even if the parent process is killed)."""
    import fcntl
    lock = _PARTIAL.with_suffix(".lock")
    with open(lock, "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        cur = json.loads(_PARTIAL.read_text()) if _PARTIAL.exists() else {}
        cur[key] = out
        _write_json(_PARTIAL, cur)
        fcntl.flock(fh, fcntl.LOCK_UN)


def _run_task(task: tuple):
    kind, args = task[0], task[1:]
    t0 = time.time()
    if kind in ("primary", "confirm"):
        seed, tier = args
        out = task_tier(seed, tier, with_cv=(kind == "primary" or tier != "A1"))
    elif kind == "ablation":
        out = task_ablation(args[0])
    elif kind == "probe":
        out = task_probe(*args)
    elif kind == "loso":
        out = task_loso(*args)
    else:
        raise ValueError(kind)
    _checkpoint(task_key(task), out)
    return task_key(task), out, time.time() - t0


def task_key(task: tuple) -> str:
    return ":".join(str(a) for a in task)


# --------------------------------------------------------------------------------------
# scheduling, checkpointing, assembly
# --------------------------------------------------------------------------------------
def _write_json(path: Path, obj) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    os.replace(tmp, path)


def run_tasks(tasks: list[tuple], partial: dict, partial_path: Path, smoke: bool) -> None:
    todo = [t for t in tasks if task_key(t) not in partial]
    skipped = len(tasks) - len(todo)
    log(f"{len(todo)} tasks to run, {skipped} already in {partial_path.name}")
    if not todo:
        return
    ctx = mp.get_context("spawn")
    with ctx.Pool(WORKERS, initializer=_init_worker, initargs=(smoke, str(partial_path))) as pool:
        for i, (key, out, secs) in enumerate(pool.imap_unordered(_run_task, todo), 1):
            partial[key] = out  # the worker already wrote it to the partial file
            extra = ""
            if isinstance(out, dict) and "f1" in out:
                extra = "  " + " ".join(f"{k}={v:.3f}" for k, v in out["f1"].items())
            log(f"done {key} ({secs:.0f}s) [{i}/{len(todo)}]{extra}")


def summarise(rows: list[dict]) -> dict:
    out = {}
    for v in ["V0", *FAMILY, "V8", "V9"]:
        f1s = np.array([r["f1"][v] for r in rows])
        accs = np.array([r["acc"][v] for r in rows])
        d = f1s - np.array([r["f1"]["V0"] for r in rows])
        out[v] = {
            "label": LABELS[v],
            "f1_mean": float(f1s.mean()), "f1_sd": float(f1s.std()),
            "acc_mean": float(accs.mean()), "acc_sd": float(accs.std()),
            "per_seed_f1": [float(x) for x in f1s],
            "per_seed_acc": [float(x) for x in accs],
            "mean_paired_diff_vs_V0": float(d.mean()),
        }
    return out


def bootstrap_mean_ci(d: np.ndarray, n: int = 10000, seed: int = 0) -> list[float]:
    rng = np.random.default_rng(seed)
    means = d[rng.integers(0, len(d), (n, len(d)))].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return [float(lo), float(hi)]


def loso_choices(primary_rows: list[dict]) -> dict:
    """Per tier, the V4-V7 rule most often chosen by training CV over the primary seeds."""
    out = {}
    for tier in ("A1", "A2", "B"):
        infos = [r["info"][tier] for r in primary_rows]
        counts = Counter(i["choice"] for i in infos)
        mean_cv = {v: float(np.mean([i["cv"][v] for i in infos])) for v in FAMILY}
        out[tier] = max(FAMILY, key=lambda v: (counts.get(v, 0), mean_cv[v]))
    return out


def loso_runs(choices: dict) -> list[tuple[str, str]]:
    runs = [("base", "V0")]
    for tier in ("A1", "A2", "B"):
        runs.append((tier, "V4"))
        if choices[tier] != "V4":
            runs.append((tier, choices[tier]))
    return runs


def assemble(partial: dict, seeds, cseeds, sites, choices, smoke: bool) -> dict:
    T = Tables(smoke=smoke)
    res = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "plan": "docs/superpowers/plans/2026-12-18-beat-paper-attempt.md",
        "paper_reference": PAPER,
        "protocol": "random stratified 80/20 split of 1,470 buildings (same splits as round one for seeds 0-4); "
                    "every choice made inside 5-fold CV on the training 80 %",
        "rule": "Beats the paper only if the mean over seeds 0-4 exceeds 0.622 by more than one sd.",
        "caveat": "Cohort (1,470 vs 1,494) and tercile cutoffs are our own; a higher number means "
                  "'exceeds the published score under the same protocol', not a head-to-head win.",
        "variants": LABELS,
        "member_settings": MEMBER_SETTINGS,
        "n_features": {k: int(v.shape[1]) for k, v in T.X.items()},
        "deviations": [
            "Confirmation seeds cut from 20 (100-119) to 10 (100-109) under plan section 7: measured cost "
            "on this machine put the full set well past the 2-hour budget.",
            "V7 training-CV score (used only to choose V8/V9's rule) is level-1 CV of the meta-model on the "
            "members' out-of-fold probabilities, not a fully nested stacking CV. V4, V5, V6 CV scores are honest.",
            "LightGBM/XGBoost member settings are lighter than backend/cls/models.py's, fixed before any run "
            "for compute (see member_settings); not tuned.",
            "V5 inner CV reuses the same 5 training folds as the stacking out-of-fold step.",
            "All models run single-threaded in 4 worker processes; Random Forest output does not depend on n_jobs.",
        ],
    }
    prim = [seed_record(partial, "primary", s) for s in seeds]
    res["primary"] = {"seeds": list(seeds), "summary": summarise(prim), "per_seed": prim}
    v0 = [r["f1"]["V0"] for r in prim]
    if not smoke:
        res["primary"]["v0_matches_round_one"] = bool(np.allclose(v0, ROUND_ONE_V0[: len(v0)], rtol=0, atol=1e-12))
    conf = [seed_record(partial, "confirm", s) for s in cseeds]
    cs = summarise(conf)
    for v in [*FAMILY, "V8", "V9"]:
        d = np.array([r["f1"][v] - r["f1"]["V0"] for r in conf])
        cs[v]["paired_diff_ci95_bootstrap"] = bootstrap_mean_ci(d)
        cs[v]["seeds_better_than_V0"] = int((d > 0).sum())
    res["confirmation"] = {"seeds": list(cseeds), "summary": cs, "per_seed": conf,
                           "ci_method": "percentile bootstrap (10,000 resamples) of per-seed paired F1 differences"}

    configs = ablation_configs(T)
    base = np.array([partial[f"ablation:{s}"]["base (66)"]["cv_f1"] for s in seeds])
    rows = []
    for k in configs:
        v = np.array([partial[f"ablation:{s}"][k]["cv_f1"] for s in seeds])
        rows.append({"config": k, "n_features": partial[f"ablation:{seeds[0]}"][k]["n_features"],
                     "cv_f1_mean": float(v.mean()), "cv_f1_sd": float(v.std()),
                     "delta_vs_base_mean": float((v - base).mean()), "per_seed": v.tolist()})
    res["block_ablation"] = {"method": "paper-style RF, pooled out-of-fold weighted F1, 5-fold CV inside each "
                                       "primary seed's training 80 %", "rows": rows}

    res["level_probe"] = {
        "method": "RandomForestRegressor(200 trees, max_features 0.3, leaf 3), out-of-fold R2; grouped = "
                  "GroupKFold(6) by site, random = KFold(5)",
        "rows": [partial[f"probe:{t}:{c}"] for t in T.probe for c in probe_configs(T)],
    }

    loso = {"method": "leave-one-site-out (one fold per site), global tercile labels, pooled predictions, "
                      "seed-0 models; variant per tier = the rule most often chosen by training CV on seeds 0-4",
            "choices": choices, "rows": []}
    for tier, variant in loso_runs(choices):
        pred = np.full(len(T.y), -1)
        site_f1 = {}
        for s in sites:
            r = partial[f"loso:{tier}:{variant}:{s}"]
            pred[r["idx"]] = r["pred"]
            site_f1[s] = f1w(T.y[r["idx"]], r["pred"])
        loso["rows"].append({"tier": tier, "variant": variant, "pooled_f1": f1w(T.y, pred),
                             "pooled_acc": float(accuracy_score(T.y, pred)),
                             "mean_site_f1": float(np.mean(list(site_f1.values()))), "site_f1": site_f1})
    res["site_holdout"] = loso

    s = res["primary"]["summary"]
    verdict = {v: {"f1_mean": s[v]["f1_mean"], "f1_sd": s[v]["f1_sd"],
                   "mean_gt_0.622": bool(s[v]["f1_mean"] > TARGET),
                   "strict_rule_mean_minus_sd_gt_0.622": bool(s[v]["f1_mean"] - s[v]["f1_sd"] > TARGET)}
               for v in [*FAMILY, "V8", "V9"]}
    res["claim"] = {
        "per_variant": verdict,
        "fair_tier_V4_V7_any_mean_gt_0.622": any(verdict[v]["mean_gt_0.622"] for v in FAMILY),
        "fair_tier_V4_V7_any_strict": any(verdict[v]["strict_rule_mean_minus_sd_gt_0.622"] for v in FAMILY),
        "sd_convention": "population sd (ddof=0) over seeds 0-4, as in reports/cls_improvement.json",
    }
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="(re)build the cached extended table and stop")
    ap.add_argument("--smoke", action="store_true", help="300 buildings, 1 seed each, scratch output")
    ap.add_argument("--scratch", default="/tmp", help="output directory for --smoke")
    ap.add_argument("--probe-only", action="store_true", help="run only the level probe (checkpointed)")
    args = ap.parse_args()
    if args.build or not EXT_PATH.exists():
        build_ext()
        if args.build:
            return
    if args.smoke:
        out_path = Path(args.scratch) / "cls_improvement2.smoke.json"
        partial_path = Path(args.scratch) / "cls_improvement2.smoke.partial.json"
        seeds, cseeds = (0,), (100,)
    else:
        out_path, partial_path = OUT_PATH, PARTIAL_PATH
        seeds, cseeds = SEEDS, CONFIRM_SEEDS
    pidfile = partial_path.with_suffix(".pid")
    if pidfile.exists():
        old = pidfile.read_text().strip()
        if old.isdigit() and Path(f"/proc/{old}").exists() and \
                "run_cls_improve2" in Path(f"/proc/{old}/cmdline").read_bytes().decode(errors="ignore"):
            log(f"another run (pid {old}) is active; not starting a second one")
            return
    pidfile.write_text(str(os.getpid()))
    partial = json.loads(partial_path.read_text()) if partial_path.exists() else {}
    T = Tables(smoke=args.smoke)
    sites = sorted(set(T.site))
    if args.smoke:
        sites = sites[:3]
    log(f"tiers: {({k: v.shape[1] for k, v in T.X.items()})}; resume from {len(partial)} finished tasks")

    tiers = ("B", "A2", "A1")  # longest first
    phase1 = [("primary", s, t) for s in seeds for t in tiers] + [("confirm", s, t) for s in cseeds for t in tiers]
    phase1 += [("ablation", s) for s in seeds]
    phase1 += [("probe", t, c) for t in T.probe for c in probe_configs(T)]
    if args.smoke:
        phase1 = [t for t in phase1 if t[0] != "probe" or t[2] in ("base (66)", "base + all A1")]
    if args.probe_only:
        phase1 = [t for t in phase1 if t[0] == "probe"]
    run_tasks(phase1, partial, partial_path, args.smoke)
    if args.probe_only:
        for t in phase1:
            log(json.dumps(partial[task_key(t)]))
        return

    choices = loso_choices([seed_record(partial, "primary", s) for s in seeds])
    log(f"leave-one-site-out rules per tier: {choices}")
    phase2 = [("loso", tier, variant, s) for tier, variant in loso_runs(choices) for s in sites]
    # longest rules first so the pool stays busy at the end
    cost = {"V7": 0, "V5": 1, "V6": 2, "V4": 3, "V0": 3}
    phase2.sort(key=lambda t: cost[t[2]])
    run_tasks(phase2, partial, partial_path, args.smoke)

    if args.smoke:  # smoke skips most probe configs; mark them so assembly still runs
        for t in T.probe:
            for c in probe_configs(T):
                partial.setdefault(f"probe:{t}:{c}", {"target": t, "config": c, "grouped_r2": None, "skipped": True})
    res = assemble(partial, seeds, cseeds, sites, choices, args.smoke)
    _write_json(out_path, res)
    log(f"wrote {out_path}")


if __name__ == "__main__":
    main()
