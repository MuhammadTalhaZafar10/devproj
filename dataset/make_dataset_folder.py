"""Build the files in dataset/ from the processed tables and the raw BDG2 files.

Run from the repository root:
    python dataset/make_dataset_folder.py [--float-format %.6g]

Reads  data/processed/bdg2_cls_buildings.parquet, data/processed/bdg2_cls_100k.parquet,
       data/raw/metadata.csv, data/raw/electricity.csv  (read in chunks, never whole)
Writes dataset/bdg2_buildings.csv, dataset/bdg2_building_weeks_sample.csv,
       dataset/buildings_catalog.json
"""
from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
PROCESSED = REPO / "data" / "processed"
RAW = REPO / "data" / "raw"

WEEK = 168
MAX_BAD = 0.10                      # share of missing/negative hours tolerated in a week
ORIGIN = pd.Timestamp("2016-01-01")  # training weeks are aligned to this date
TARGET_WEEK = pd.Timestamp("2017-02-03")  # a Friday, 57 whole weeks after ORIGIN
SAMPLE_ROWS, SEED = 10_000, 42
CHUNK_WEEKS = 4


def target_index() -> int:
    days = (TARGET_WEEK - ORIGIN).days
    assert days % 7 == 0
    return days // 7


def check_timestamps() -> int:
    ts = pd.read_csv(RAW / "electricity.csv", usecols=["timestamp"], parse_dates=["timestamp"])["timestamp"]
    assert ts.is_monotonic_increasing and ts.iloc[0] == ORIGIN, "unexpected timestamp layout"
    assert (ts.diff().dropna() == pd.Timedelta(hours=1)).all(), "timestamps are not hourly"
    return len(ts) // WEEK


def stream_weeks(cols: list[str], n_weeks: int):
    """Yield (first_week_index, array[weeks, WEEK, buildings]) reading CHUNK_WEEKS weeks at a time."""
    reader = pd.read_csv(
        RAW / "electricity.csv", usecols=["timestamp", *cols], chunksize=WEEK * CHUNK_WEEKS
    )
    w0 = 0
    for chunk in reader:
        vals = chunk[cols].to_numpy(dtype=np.float64)
        k = min(len(vals) // WEEK, n_weeks - w0)
        if k <= 0:
            break
        yield w0, vals[: k * WEEK].reshape(k, WEEK, len(cols))
        w0 += k


def pick_weeks(cols: list[str], n_weeks: int, target: int) -> np.ndarray:
    """Pass 1: per building the usable week nearest to ``target`` (ties go to the earlier week)."""
    usable = np.zeros((n_weeks, len(cols)), dtype=bool)
    for w0, block in stream_weeks(cols, n_weeks):
        bad = np.isnan(block) | (block < 0)
        clean = np.where(bad, np.nan, block)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)  # all-NaN weeks
            mean = np.nanmean(clean, axis=1)
        usable[w0 : w0 + len(block)] = (bad.mean(axis=1) <= MAX_BAD) & (np.nan_to_num(mean) > 0)
    order = sorted(range(n_weeks), key=lambda w: (abs(w - target), w))
    chosen = np.full(len(cols), -1)
    for j in range(len(cols)):
        for w in order:
            if usable[w, j]:
                chosen[j] = w
                break
    return chosen


def collect_weeks(cols: list[str], n_weeks: int, chosen: np.ndarray) -> np.ndarray:
    """Pass 2: the 168 hourly values of each building's chosen week (NaN where missing or negative)."""
    out = np.full((len(cols), WEEK), np.nan)
    for w0, block in stream_weeks(cols, n_weeks):
        for j in np.where((chosen >= w0) & (chosen < w0 + len(block)))[0]:
            out[j] = block[chosen[j] - w0, :, j]
    out[out < 0] = np.nan
    return out


def make_catalog(buildings: pd.DataFrame) -> tuple[list[dict], int, list[str]]:
    meta = pd.read_csv(RAW / "metadata.csv", usecols=["building_id", "sqm"]).set_index("building_id")
    buildings = buildings.sort_values("building_id").reset_index(drop=True)
    cols = buildings["building_id"].tolist()
    n_weeks = check_timestamps()
    target = target_index()
    chosen = pick_weeks(cols, n_weeks, target)
    weeks = collect_weeks(cols, n_weeks, np.where(chosen < 0, 0, chosen))
    entries, skipped = [], []
    for j, row in enumerate(buildings.itertuples(index=False)):
        if chosen[j] < 0:  # no week meets the usability rule: left out rather than faked
            skipped.append(str(row.building_id))
            continue
        use = row.primaryspaceusage
        hourly = [None if np.isnan(v) else round(float(v), 3) for v in weeks[j]]
        entries.append({
            "building_id": str(row.building_id),
            "site_id": str(row.site_id),
            "primary_use": "Unknown" if pd.isna(use) or str(use).strip() == "" else str(use),
            "sqm": round(float(meta.loc[row.building_id, "sqm"]), 1),
            "performance_class": str(row.performance_class),
            "eui_kwh_m2_yr": round(float(row.eui_kwh_m2_yr), 1),
            "sample_week": {
                "week_start": (ORIGIN + pd.Timedelta(weeks=int(chosen[j]))).strftime("%Y-%m-%d"),
                "hourly_kwh": hourly,
            },
        })
    return entries, int(((chosen != target) & (chosen >= 0)).sum()), skipped


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--float-format", default="%.6g", help="CSV float format (6 significant digits)")
    args = ap.parse_args()

    buildings = pd.read_parquet(PROCESSED / "bdg2_cls_buildings.parquet")
    buildings.to_csv(OUT / "bdg2_buildings.csv", index=False, float_format=args.float_format)

    weeks = pd.read_parquet(PROCESSED / "bdg2_cls_100k.parquet")
    sample = weeks.sample(n=SAMPLE_ROWS, random_state=SEED).sort_values(["building_id", "week_start"])
    sample["week_start"] = pd.to_datetime(sample["week_start"]).dt.strftime("%Y-%m-%d")
    sample.to_csv(OUT / "bdg2_building_weeks_sample.csv", index=False, float_format=args.float_format)
    del weeks

    entries, n_fallback, skipped = make_catalog(buildings)
    with open(OUT / "buildings_catalog.json", "w", encoding="utf-8") as f:
        json.dump(entries, f, separators=(",", ":"), allow_nan=False)
    print(f"buildings={len(buildings)} sample_rows={len(sample)} catalog={len(entries)} fallback_weeks={n_fallback} skipped={skipped}")


if __name__ == "__main__":
    main()
