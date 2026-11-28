import numpy as np
import pytest

from dsr.paper import first_trust, running_psr
from dsr.stats import psr


def test_running_psr_matches_psr():
    r = np.random.default_rng(0).standard_t(5, (300, 3)) * 0.01 + 0.001
    p = running_psr(r)
    assert np.isnan(p[:19]).all()
    for j in range(3):
        assert p[-1, j] == pytest.approx(psr(r[:, j]), rel=1e-6)
        assert p[99, j] == pytest.approx(psr(r[:100, j]), rel=1e-6)


def test_first_trust():
    p = np.array([[0.1, 0.1], [0.96, 0.2], [0.97, 0.3]])
    assert list(first_trust(p, np.arange(3), 0.95)) == [1, -1]
    assert list(first_trust(p, np.array([2]), 0.95)) == [2, -1]
