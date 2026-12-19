"""Extended scale-free meter + weather features (tier A1 of the second improvement attempt).

Every meter feature is computed on the series divided by its own mean, so multiplying a
meter by a constant cannot change any output (``backend/tests/test_features_ext.py``
asserts this). Deliberately absent, because they reveal absolute level even though they
are scale-free: meter resolution or quantisation step, counts of distinct values, share of
zero hour-to-hour changes, and anything else built from the raw value grid.

Blocks (column prefix):
  tmp_   temperature response on daily means (change-point fit, Spearman by season)
  spec_  spectrum: share of power at 24 h, 12 h, 8 h, 168 h; spectral entropy
  dp_    daily-profile structure: per-building k-means (k = 4) on day shapes
  dyn_   dynamics: ramps, rise and fall hours, peak-hour variability, permutation entropy
  base_  base load and duration curve
  lt_    long-term: monthly trend, year ratio, seasonal amplitude, summer/winter ratio
  wk_    across-week stability: median and IQR of the 54 weekly shape features
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.cluster import KMeans

from backend.cls.features import shape_features

BLOCKS = {
    "temperature": "tmp_",
    "spectrum": "spec_",
    "daily_profile": "dp_",
    "dynamics": "dyn_",
    "base_load": "base_",
    "long_term": "lt_",
    "weekly_stability": "wk_",
}
WEEK = 168
MIN_DAY_HOURS = 20          # a day enters day-level features if at least this many hours are valid
MAX_WEEK_MISSING = 0.10     # same tolerance as the existing building-week table
SEASONS = {"djf": (12, 1, 2), "mam": (3, 4, 5), "jja": (6, 7, 8), "son": (9, 10, 11)}
SPEC_PERIODS = (24, 12, 8, 168)
FLAT_DAY_CV = 0.05


def _weekly_names() -> list[str]:
    hours = np.tile(np.arange(24), 7)
    dows = np.repeat(np.arange(7), 24)
    x = np.ones((1, WEEK)) + np.arange(WEEK) % 5 * 0.01
    return list(shape_features(x, hours, dows, np.arange(WEEK, dtype=float)[None, :]).columns)


WEEKLY_NAMES = _weekly_names()


def _safe_corr(a: np.ndarray, b: np.ndarray) -> float:
    if len(a) < 3:
        return 0.0
    a = a - a.mean()
    b = b - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 1e-12 else 0.0


def _spearman(a: np.ndarray, b: np.ndarray) -> float:
    if len(a) < 10:
        return 0.0
    return _safe_corr(rankdata(a), rankdata(b))


def _temperature(dl: np.ndarray, dt: np.ndarray, dmonth: np.ndarray, hourly_var: float) -> dict:
    """dl, dt: daily mean normalised load and daily mean temperature on valid days."""
    f = {"tmp_heat_slope": 0.0, "tmp_cool_slope": 0.0,
         "tmp_balance_point": float(np.median(dt)) if len(dt) else 0.0,
         "tmp_cp_r2": 0.0, "tmp_spearman_all": 0.0}
    for s in SEASONS:
        f[f"tmp_spearman_{s}"] = 0.0
    f["tmp_var_share"] = 0.0
    if len(dl) < 30 or dt.std() < 1e-6:
        return f
    f["tmp_spearman_all"] = _spearman(dl, dt)
    for s, months in SEASONS.items():
        sel = np.isin(dmonth, months)
        f[f"tmp_spearman_{s}"] = _spearman(dl[sel], dt[sel])
    sst = float(((dl - dl.mean()) ** 2).sum())
    if sst < 1e-12:
        return f
    best = None
    for tb in np.unique(np.quantile(dt, np.linspace(0.1, 0.9, 17))):
        design = np.column_stack([np.ones_like(dt), np.maximum(tb - dt, 0), np.maximum(dt - tb, 0)])
        coef, *_ = np.linalg.lstsq(design, dl, rcond=None)
        sse = float(((design @ coef - dl) ** 2).sum())
        if best is None or sse < best[0] - 1e-12:
            best = (sse, tb, coef, design @ coef)
    sse, tb, coef, fitted = best
    f["tmp_heat_slope"] = float(coef[1])
    f["tmp_cool_slope"] = float(coef[2])
    f["tmp_balance_point"] = float(tb)
    f["tmp_cp_r2"] = float(max(0.0, 1.0 - sse / sst))
    f["tmp_var_share"] = float(min(1.0, fitted.var() / hourly_var)) if hourly_var > 1e-12 else 0.0
    return f


def _spectrum(rf: np.ndarray) -> dict:
    s = rf - rf.mean()
    power = np.abs(np.fft.rfft(s)) ** 2
    power = power[1:]  # drop DC
    t = len(rf)
    freqs = np.fft.rfftfreq(t)[1:]
    total = power.sum()
    f = {}
    for p in SPEC_PERIODS:
        band = np.abs(freqs - 1.0 / p) <= 2.0 / t
        f[f"spec_share_{p}h"] = float(power[band].sum() / total) if total > 1e-12 else 0.0
    if total > 1e-12 and len(power) > 1:
        p = power / total
        p = p[p > 0]
        f["spec_entropy"] = float(-(p * np.log(p)).sum() / np.log(len(power)))
    else:
        f["spec_entropy"] = 0.0
    return f


def _daily_profile(days: np.ndarray, seed: int = 0) -> tuple[dict, np.ndarray]:
    """days: (n_valid_days, 24) filled normalised days. Returns features and day shapes."""
    f = {f"dp_cluster_share_{i}": 0.0 for i in range(1, 5)}
    f.update({"dp_within_dist": 0.0, "dp_discord": 0.0, "dp_flat_share": 0.0})
    dm = days.mean(axis=1)
    use = dm > 1e-12
    shapes = days[use] / dm[use, None]
    if len(shapes) < 8:
        return f, shapes
    f["dp_flat_share"] = float((shapes.std(axis=1) < FLAT_DAY_CV).mean())
    distinct = len(np.unique(np.round(shapes, 9), axis=0))
    k = min(4, distinct)
    if k <= 1:
        f["dp_cluster_share_1"] = 1.0
        return f, shapes
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        km = KMeans(n_clusters=k, n_init=4, random_state=seed).fit(shapes)
    shares = np.sort(np.bincount(km.labels_, minlength=4) / len(shapes))[::-1]
    for i in range(4):
        f[f"dp_cluster_share_{i + 1}"] = float(shares[i])
    dist = np.sqrt(((shapes - km.cluster_centers_[km.labels_]) ** 2).mean(axis=1))
    f["dp_within_dist"] = float(dist.mean())
    top = max(1, int(np.ceil(0.05 * len(dist))))
    f["dp_discord"] = float(np.sort(dist)[-top:].mean())
    return f, shapes


def _perm_entropy(r: np.ndarray, order: int = 3) -> float:
    """Normalised permutation entropy over windows that are complete and free of ties."""
    t = len(r)
    if t < order + 1:
        return 0.0
    w = np.stack([r[i: t - order + 1 + i] for i in range(order)], axis=1)
    ok = ~np.isnan(w).any(axis=1)
    w = w[ok]
    srt = np.sort(w, axis=1)
    ok = (np.diff(srt, axis=1) > 0).all(axis=1)
    w = w[ok]
    if len(w) < 10:
        return 0.0
    ranks = np.argsort(w, axis=1)
    code = ranks[:, 0] * 9 + ranks[:, 1] * 3 + ranks[:, 2]
    _, counts = np.unique(code, return_counts=True)
    p = counts / counts.sum()
    return float(-(p * np.log(p)).sum() / np.log(6))


def _circ_spread(h: np.ndarray) -> float:
    if len(h) == 0:
        return 0.0
    ang = 2 * np.pi * h / 24.0
    return float(1.0 - np.hypot(np.cos(ang).mean(), np.sin(ang).mean()))


def _one(rn: np.ndarray, temp: np.ndarray, cal: dict) -> dict:
    t = len(rn)
    nd = t // 24
    rf = np.where(np.isnan(rn), 1.0, rn)
    f: dict[str, float] = {}

    # ---- day matrix -------------------------------------------------------------------
    dmat = rn.reshape(nd, 24)
    nvalid = (~np.isnan(dmat)).sum(axis=1)
    vday = nvalid >= MIN_DAY_HOURS
    with np.errstate(all="ignore"):
        dmean = np.nanmean(np.where(vday[:, None], dmat, np.nan), axis=1)
    days = np.where(np.isnan(dmat), dmean[:, None], dmat)[vday]
    dl = dmean[vday]
    dt = temp.reshape(nd, 24).mean(axis=1)[vday]
    ddow = cal["day_dow"][vday]
    dmonth = cal["day_month"][vday]
    dindex = np.arange(nd)[vday]

    # ---- temperature ------------------------------------------------------------------
    hourly_var = float(np.nanvar(days)) if days.size else 0.0
    f.update(_temperature(dl, dt, dmonth, hourly_var))

    # ---- spectrum ---------------------------------------------------------------------
    f.update(_spectrum(rf))

    # ---- daily profile ----------------------------------------------------------------
    dpf, _ = _daily_profile(days)
    f.update(dpf)
    if len(days) >= 2:
        consecutive = np.diff(dindex) == 1
        a, b = days[:-1][consecutive], days[1:][consecutive]
        if len(a):
            a = a - a.mean(axis=1, keepdims=True)
            b = b - b.mean(axis=1, keepdims=True)
            den = np.sqrt((a * a).sum(axis=1) * (b * b).sum(axis=1))
            c = np.divide((a * b).sum(axis=1), den, out=np.zeros(len(a)), where=den > 1e-12)
            f["dp_day_corr"] = float(c.mean())
        else:
            f["dp_day_corr"] = 0.0
    else:
        f["dp_day_corr"] = 0.0

    # ---- dynamics ---------------------------------------------------------------------
    ramps = np.abs(np.diff(rn))
    ramps = ramps[~np.isnan(ramps)]
    f["dyn_ramp_mean"] = float(ramps.mean()) if len(ramps) else 0.0
    if len(days):
        daymax_ramp = np.abs(np.diff(days, axis=1)).max(axis=1)
        f["dyn_daymax_ramp_q50"] = float(np.quantile(daymax_ramp, 0.5))
        f["dyn_daymax_ramp_q90"] = float(np.quantile(daymax_ramp, 0.9))
        wkday = days[ddow < 5] if (ddow < 5).any() else days
        prof = wkday.mean(axis=0)
        step = np.roll(prof, -1) - prof            # change from hour h to h+1
        f["dyn_rise_hour"] = float((np.argmax(step) + 1) % 24)
        f["dyn_fall_hour"] = float((np.argmin(step) + 1) % 24)
        nonflat = days.std(axis=1) > FLAT_DAY_CV * np.maximum(days.mean(axis=1), 1e-12)
        f["dyn_peak_hour_spread"] = _circ_spread(days[nonflat].argmax(axis=1).astype(float))
    else:
        for k in ("dyn_daymax_ramp_q50", "dyn_daymax_ramp_q90", "dyn_rise_hour",
                  "dyn_fall_hour", "dyn_peak_hour_spread"):
            f[k] = 0.0
    f["dyn_perm_entropy"] = _perm_entropy(rn)

    # ---- base load and duration curve -------------------------------------------------
    for q in (0.01, 0.10, 0.90, 0.99):
        f[f"base_q{int(round(q * 100)):02d}"] = float(np.nanquantile(rn, q))
    if len(days):
        dmax = days.max(axis=1)
        bpr = np.divide(days.min(axis=1), dmax, out=np.zeros(len(days)), where=dmax > 1e-12)
        wk, we = ddow < 5, ddow >= 5
        f["base_bpr_workday"] = float(bpr[wk].mean()) if wk.any() else 0.0
        f["base_bpr_weekend"] = float(bpr[we].mean()) if we.any() else 0.0
        hol = 0.0
        if wk.any() and we.any():
            med_wk, med_we = np.median(dl[wk]), np.median(dl[we])
            if med_we < 0.9 * med_wk:
                hol = float((dl[wk] < 0.5 * (med_wk + med_we)).mean())
        f["base_holiday_share"] = hol
    else:
        f["base_bpr_workday"] = f["base_bpr_weekend"] = f["base_holiday_share"] = 0.0

    # ---- long-term --------------------------------------------------------------------
    keys = [cal["year"], cal["month"]]
    monthly = pd.Series(rn).groupby(keys).agg(["mean", "count", "size"])
    good = monthly["count"] >= 0.5 * monthly["size"]
    mm = monthly["mean"][good]
    if len(mm) >= 3:
        idx = np.array([cal["ym_index"][(int(k[0]), int(k[1]))] for k in mm.index], dtype=float)
        f["lt_trend_per_year"] = float(np.polyfit(idx, mm.to_numpy(), 1)[0] * 12)
    else:
        f["lt_trend_per_year"] = 0.0
    years = cal["year"]
    uy = np.unique(years)
    ratio = 1.0
    if len(uy) >= 2:
        with np.errstate(all="ignore"):
            m1, m2 = np.nanmean(rn[years == uy[0]]), np.nanmean(rn[years == uy[-1]])
        if np.isfinite(m1) and np.isfinite(m2) and m1 > 1e-12:
            ratio = float(np.clip(m2 / m1, 0.0, 10.0))
    f["lt_year_ratio"] = ratio
    moy = pd.Series(mm.to_numpy()).groupby([k[1] for k in mm.index]).mean() if len(mm) else pd.Series(dtype=float)
    f["lt_season_amp"] = float(moy.max() - moy.min()) if len(moy) >= 2 else 0.0
    summer = moy[moy.index.isin([6, 7, 8])]
    winter = moy[moy.index.isin([12, 1, 2])]
    sw = 1.0
    if len(summer) and len(winter) and winter.mean() > 1e-12:
        sw = float(np.clip(summer.mean() / winter.mean(), 0.0, 10.0))
    f["lt_summer_winter"] = sw

    # ---- across-week stability --------------------------------------------------------
    nw = t // WEEK
    med = np.zeros(len(WEEKLY_NAMES))
    iqr = np.zeros(len(WEEKLY_NAMES))
    if nw >= 1:
        w = rn[: nw * WEEK].reshape(nw, WEEK)
        wt = temp[: nw * WEEK].reshape(nw, WEEK)
        with np.errstate(all="ignore"):
            ok = (np.isnan(w).mean(axis=1) <= MAX_WEEK_MISSING) & (np.nan_to_num(np.nanmean(w, axis=1)) > 0)
        if ok.any():
            wf = shape_features(w[ok], cal["week_hours"], cal["week_dows"], wt[ok]).to_numpy()
            q25, q50, q75 = np.quantile(wf, [0.25, 0.5, 0.75], axis=0)
            med, iqr = q50, q75 - q25
    for i, name in enumerate(WEEKLY_NAMES):
        f[f"wk_med_{name}"] = float(med[i])
        f[f"wk_iqr_{name}"] = float(iqr[i])
    return f


def _calendar(stamps: pd.DatetimeIndex) -> dict:
    stamps = pd.DatetimeIndex(stamps)
    t = len(stamps)
    nd = t // 24
    daily = stamps[::24][:nd]
    year, month = stamps.year.to_numpy(), stamps.month.to_numpy()
    y0, m0 = int(year[0]), int(month[0])
    ym_index = {(int(y), int(m)): (int(y) - y0) * 12 + (int(m) - m0) for y, m in set(zip(year, month))}
    return {
        "day_dow": daily.day_of_week.to_numpy(),
        "day_month": daily.month.to_numpy(),
        "ym_index": ym_index,
        "year": year,
        "month": month,
        "week_hours": stamps.hour.to_numpy()[:WEEK],
        "week_dows": stamps.day_of_week.to_numpy()[:WEEK],
    }


def extended_features(x: np.ndarray, stamps, temp: np.ndarray) -> pd.DataFrame:
    """Tier-A1 features for N hourly series of length T.

    x      (N, T) hourly kWh, NaN allowed; every row must have a strictly positive mean.
    stamps (T,) hourly timestamps starting at midnight; T a multiple of 24.
    temp   (N, T) site air temperature, NaN-free.
    """
    x = np.atleast_2d(np.asarray(x, dtype=np.float64))
    temp = np.atleast_2d(np.asarray(temp, dtype=np.float64))
    stamps = pd.DatetimeIndex(stamps)
    n, t = x.shape
    if t % 24 or len(stamps) != t or temp.shape != x.shape:
        raise ValueError("x, temp and stamps must align and T must be a multiple of 24")
    if stamps[0].hour != 0:
        raise ValueError("stamps must start at midnight")
    with np.errstate(all="ignore"):
        mean = np.nanmean(x, axis=1)
    if not np.all(mean > 0):
        raise ValueError("rows with non-positive mean must be dropped first")
    cal = _calendar(stamps)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # empty-slice means on all-missing days/weeks
        rows = [_one(x[i] / mean[i], temp[i], cal) for i in range(n)]
    out = pd.DataFrame(rows)
    return out.replace([np.inf, -np.inf], np.nan).fillna(0.0)


def ext_feature_names() -> list[str]:
    stamps = pd.date_range("2016-01-01", periods=24 * 7 * 2, freq="h")
    rng = np.random.default_rng(0)
    x = 1.0 + rng.random((1, len(stamps)))
    temp = rng.normal(10, 5, (1, len(stamps)))
    return list(extended_features(x, stamps, temp).columns)
