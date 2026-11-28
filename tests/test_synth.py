import numpy as np
import pytest

from dsr.synth import family


def test_family_shape_and_moments():
    f = family(5, 20000, true_sr=0.05, seed=1)
    assert f.shape == (20000, 5)
    assert list(f.columns[:2]) == ["s000", "s001"]
    assert str(f.index[0].date()) == "2010-01-04"
    sr = f.mean() / f.std()
    assert np.allclose(sr, 0.05, atol=0.02)


def test_family_fat_tails_unit_variance():
    f = family(4, 40000, df=5, seed=2)
    assert np.allclose(f.std(), 0.01, rtol=0.05)
    kurt = ((f - f.mean()) ** 4).mean() / f.var(ddof=0) ** 2
    assert (kurt > 5).all()


def test_family_correlation():
    c = family(20, 5000, rho=0.5, seed=3).corr().to_numpy()
    assert abs(c[np.triu_indices(20, 1)].mean() - 0.5) < 0.03


def test_family_true_sr_per_strategy():
    f = family(3, 30000, true_sr=np.array([0.0, 0.05, 0.1]), seed=4)
    assert np.allclose(f.mean() / f.std(), [0.0, 0.05, 0.1], atol=0.02)


def test_family_seeded():
    assert family(3, 50, seed=9).equals(family(3, 50, seed=9))


def test_family_ar():
    f = family(4, 40000, ar=0.2, seed=5)
    assert np.allclose([f[c].autocorr() for c in f], 0.2, atol=0.03)
    assert np.allclose(f.std(), 0.01, rtol=0.05)


def test_family_skew():
    f = family(4, 40000, true_sr=0.05, skew=True, seed=6)
    d = f - f.mean()
    assert ((d**3).mean() / f.var(ddof=0) ** 1.5 < -1).all()
    assert np.allclose(f.std(), 0.01, rtol=0.05)
    assert np.allclose(f.mean() / f.std(), 0.05, atol=0.02)


def test_family_df_and_skew_conflict():
    with pytest.raises(ValueError):
        family(2, 10, df=5, skew=True)


def test_family_groups():
    c = family(20, 20000, groups=4, rho_group=0.6, seed=7).corr().to_numpy()
    block = np.kron(np.eye(4), np.ones((5, 5))).astype(bool)
    off = ~np.eye(20, dtype=bool)
    assert abs(c[block & off].mean() - 0.6) < 0.03
    assert abs(c[~block].mean()) < 0.03


def test_family_groups_bad():
    with pytest.raises(ValueError):
        family(4, 10, rho=0.6, groups=2, rho_group=0.6)
