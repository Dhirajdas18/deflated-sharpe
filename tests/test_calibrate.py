from statistics import NormalDist

import pytest

from dsr.calibrate import quantile_bar, simulate


def test_quantile_bar_value():
    assert quantile_bar(1, 0.5) == pytest.approx(0.5 * NormalDist().inv_cdf(0.95))
    assert quantile_bar(100, 1.0) == pytest.approx(3.28, abs=0.01)


def test_simulate_shape_seeded():
    a = simulate(10, 200, reps=5, seed=1)
    assert list(a.columns) == ["dsr", "psr", "qbar_pass", "picked_real"]
    assert len(a) == 5
    assert a.equals(simulate(10, 200, reps=5, seed=1))


def test_simulate_null_qbar_near_5pct():
    a = simulate(20, 500, reps=400, seed=2)
    assert 0.02 <= a.qbar_pass.mean() <= 0.09
    assert not a.picked_real.any()  # no real edge to pick


def test_simulate_edge_picks_column_0():
    a = simulate(10, 2000, reps=20, edge=0.15, seed=3)
    assert a.picked_real.mean() > 0.9
