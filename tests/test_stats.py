import math
from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest

from dsr.stats import (
    annualise,
    dsr,
    expected_max,
    min_trl,
    min_trl_moments,
    moments,
    psr,
    psr_moments,
)

N = NormalDist()


def series(seed=0, n=1000, mu=0.0005, sd=0.01):
    return np.random.default_rng(seed).normal(mu, sd, n)


def test_psr_half_at_threshold():
    r = series()
    assert psr(r, sr_star=moments(r)[0]) == pytest.approx(0.5)


def test_psr_matches_formula():
    r = series(1)
    sr, n, g3, g4 = moments(r)
    v = 1 - g3 * sr + (g4 - 1) / 4 * sr**2
    assert psr(r) == pytest.approx(N.cdf(sr * math.sqrt(n - 1) / math.sqrt(v)))


def test_expected_max_value():
    assert expected_max(100, 1.0) == pytest.approx(2.531, abs=1e-3)
    assert expected_max(1, 1.0) == 0.0


def test_expected_max_vs_simulation():
    draws = np.random.default_rng(3).standard_normal((4000, 100)).max(axis=1)
    assert draws.mean() == pytest.approx(expected_max(100, 1.0), abs=0.05)


def test_dsr_one_trial_is_psr0():
    r = series(2)
    assert dsr(r, np.array([moments(r)[0]])) == pytest.approx(psr(r, 0.0))


def test_dsr_equal_trials_is_psr0():
    r = series(2)
    assert dsr(r, np.full(20, 0.03)) == pytest.approx(psr(r, 0.0))


def test_dsr_matches_reference_case():
    rng = np.random.default_rng(7)
    r = 0.0005 + 0.01 * rng.standard_t(5, 1500)
    trials = rng.normal(0, 0.02, 50)
    # moving-average-backtest c96255a, mab.overfit.deflated_sharpe on the same case
    assert dsr(pd.Series(r), trials) == pytest.approx(0.017902673697151917, rel=1e-9)


def test_min_trl_inverts_psr():
    r = series(4, mu=0.001)
    sr, _, g3, g4 = moments(r)
    v = 1 - g3 * sr + (g4 - 1) / 4 * sr**2
    n = min_trl(r)
    assert N.cdf(sr * math.sqrt(n - 1) / math.sqrt(v)) == pytest.approx(0.95, abs=1e-9)
    assert min_trl(r, sr_star=sr) == math.inf
    assert min_trl(r, sr_star=sr + 0.01) == math.inf


def test_bad_input_raises():
    with pytest.raises(ValueError):
        psr(np.array([0.01, 0.02]))
    with pytest.raises(ValueError):
        psr(np.full(50, 0.01))
    r = series(5, n=100)
    r_nan = np.r_[r, np.nan, np.nan]
    assert psr(r_nan) == pytest.approx(psr(r))


def test_annualise_calendar():
    idx = pd.bdate_range("2020-01-01", "2020-12-31")
    years = (idx[-1] - idx[0]).days / 365.25
    assert annualise(0.05, idx) == pytest.approx(0.05 * math.sqrt(len(idx) / years))
    short = idx.delete(range(100, 110))
    assert (short[-1] - short[0]).days == (idx[-1] - idx[0]).days
    assert annualise(0.05, short) == pytest.approx(0.05 * math.sqrt(len(short) / years))


def test_moment_forms_match_series_forms():
    r = series(6, mu=0.001)
    sr, n, g3, g4 = moments(r)
    assert psr_moments(sr, n, g3, g4, 0.01) == psr(r, 0.01)
    assert min_trl_moments(sr, g3, g4) == min_trl(r)
