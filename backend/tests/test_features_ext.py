import numpy as np
import pandas as pd
import pytest

from backend.cls.features_ext import BLOCKS, ext_feature_names, extended_features

# Ten weeks spread over two calendar years so the long-term and seasonal code paths run.
STAMPS = pd.date_range("2016-12-05", periods=24 * 7 * 10, freq="h")


def _series(n=3, seed=0):
    rng = np.random.default_rng(seed)
    hours = STAMPS.hour.to_numpy()
    weekday = (STAMPS.day_of_week.to_numpy() < 5).astype(float)
    day = np.arange(len(STAMPS)) / 24.0
    out = []
    for i in range(n):
        base = 50 + 20 * np.sin(2 * np.pi * (hours - 6 - i) / 24) * (0.5 + weekday)
        trend = 5 * np.sin(2 * np.pi * day / 30)
        out.append(np.abs(base + trend + rng.normal(0, 4, len(STAMPS))) + 1.0)
    return np.stack(out)


def _temp(n=3, seed=1):
    rng = np.random.default_rng(seed)
    day = np.arange(len(STAMPS)) / 24.0
    base = 5 + 10 * np.sin(2 * np.pi * day / 70) + 4 * np.sin(2 * np.pi * STAMPS.hour.to_numpy() / 24)
    return np.stack([base + rng.normal(0, 1, len(STAMPS)) for _ in range(n)])


@pytest.mark.parametrize("c", [0.01, 1000.0])
def test_extended_features_are_scale_free(c):
    x, temp = _series(), _temp()
    a = extended_features(x, STAMPS, temp)
    b = extended_features(x * c, STAMPS, temp)
    np.testing.assert_allclose(a.to_numpy(), b.to_numpy(), rtol=1e-7, atol=1e-9)


def test_missing_hours_give_finite_features():
    x = _series()
    rng = np.random.default_rng(3)
    x[rng.random(x.shape) < 0.10] = np.nan
    out = extended_features(x, STAMPS, _temp())
    assert np.isfinite(out.to_numpy()).all()


def test_constant_series_gives_finite_features():
    x = np.full((2, len(STAMPS)), 7.5)
    out = extended_features(x, STAMPS, _temp(2))
    assert np.isfinite(out.to_numpy()).all()


def test_output_is_deterministic():
    x, temp = _series(), _temp()
    a = extended_features(x, STAMPS, temp)
    b = extended_features(x, STAMPS, temp)
    pd.testing.assert_frame_equal(a, b)


def test_column_names_are_fixed_and_unique():
    names = ext_feature_names()
    out = extended_features(_series(), STAMPS, _temp())
    assert list(out.columns) == names
    assert len(set(names)) == len(names)
    # Every column belongs to exactly one ablation block.
    owners = [[b for b, prefix in BLOCKS.items() if n.startswith(prefix)] for n in names]
    assert all(len(o) == 1 for o in owners)


def test_non_positive_mean_is_rejected():
    x = _series()
    x[1] = 0.0
    with pytest.raises(ValueError):
        extended_features(x, STAMPS, _temp())


def test_temperature_response_finds_heating_slope():
    temp = _temp(1)
    daily_t = temp.reshape(1, -1, 24).mean(axis=2).repeat(24, axis=1)
    x = 10 + 2.0 * np.maximum(12 - daily_t, 0)  # heating-only building
    out = extended_features(x, STAMPS, temp)
    assert out["tmp_heat_slope"].iloc[0] > 0.05
    assert abs(out["tmp_cool_slope"].iloc[0]) < 0.02
    assert out["tmp_cp_r2"].iloc[0] > 0.9
