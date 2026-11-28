import time

import numpy as np
import pytest

from dsr.trials import n_clusters, n_liji, n_participation, sr_se


def blocks(k, size, within):
    c = np.kron(np.eye(k), np.full((size, size), within))
    np.fill_diagonal(c, 1.0)
    return c


def test_identity_counts_every_try():
    c = np.eye(20)
    assert n_participation(c) == pytest.approx(20)
    assert n_liji(c) == pytest.approx(20)
    assert n_clusters(c) == 20


def test_all_one_idea():
    c = np.ones((20, 20))
    assert n_participation(c) == pytest.approx(1)
    assert n_liji(c) == pytest.approx(1)
    assert n_clusters(c) == 1


def test_blocks():
    c = blocks(4, 5, 0.9)
    assert n_clusters(c) == 4
    assert 4 <= n_liji(c) <= 8
    assert 3.5 <= n_participation(c) <= 6


def test_cluster_speed():
    c = np.corrcoef(np.random.default_rng(0).standard_normal((300, 1000)), rowvar=False)
    t = time.time()
    n_clusters(c)
    assert time.time() - t < 2


def test_sr_se():
    r = np.random.default_rng(1).normal(0, 0.01, 2000)
    assert sr_se(r) == pytest.approx(1 / np.sqrt(2000), rel=0.05)
