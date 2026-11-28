"""Probabilistic and deflated Sharpe ratios and the minimum track record length
(Bailey & López de Prado 2012, 2014).

All Sharpe ratios here are per period (daily), not annualised; `annualise` converts one for
display by calendar time. Kurtosis is the plain kind (normal = 3).
"""

import math
from statistics import NormalDist

import numpy as np
import pandas as pd

EULER = 0.5772156649
N = NormalDist()


def moments(r) -> tuple[float, int, float, float]:
    """(Sharpe, count, skew, kurtosis) of a return series, NaNs dropped. Sharpe uses the sample
    standard deviation; skew and kurtosis are population moments."""
    x = np.asarray(r, float)
    x = x[~np.isnan(x)]
    if len(x) < 3:
        raise ValueError(f"need at least 3 returns, got {len(x)}")
    sd = x.std(ddof=1)
    if sd == 0:
        raise ValueError("returns are constant: Sharpe ratio undefined")
    d = x - x.mean()
    m2 = (d**2).mean()
    skew, kurt = (d**3).mean() / m2**1.5, (d**4).mean() / m2**2
    return float(x.mean() / sd), len(x), float(skew), float(kurt)


def _z(sr: float, n: int, g3: float, g4: float, sr_star: float) -> float:
    v = 1 - g3 * sr + (g4 - 1) / 4 * sr**2
    if v <= 0:  # can't happen for real moments (g4 >= g3² + 1); guards rounding
        raise ValueError("Sharpe standard error undefined for these moments")
    return (sr - sr_star) * math.sqrt(n - 1) / math.sqrt(v)


def psr_moments(sr: float, n: int, g3: float, g4: float, sr_star: float = 0.0) -> float:
    """PSR from a Sharpe ratio, return count, skew and kurtosis."""
    return N.cdf(_z(sr, n, g3, g4, sr_star))


def psr(r, sr_star: float = 0.0) -> float:
    """Probability the true Sharpe ratio is above `sr_star`, allowing for skew and fat tails."""
    return psr_moments(*moments(r), sr_star)


def expected_max(n_trials: int, sd: float) -> float:
    """Expected best Sharpe of `n_trials` unskilled variants whose Sharpes spread with `sd`."""
    if n_trials <= 1:
        return 0.0
    return sd * ((1 - EULER) * N.inv_cdf(1 - 1 / n_trials)
                 + EULER * N.inv_cdf(1 - 1 / (n_trials * math.e)))


def dsr(r, trial_srs) -> float:
    """PSR against the luck bar: the best Sharpe the trials would reach with no skill at all.
    `trial_srs`: daily Sharpe of every variant tried, the chosen one included."""
    t = np.asarray(trial_srs, float)
    sd = float(t.std(ddof=1)) if len(t) > 1 else 0.0
    return psr(r, expected_max(len(t), sd))


def min_trl(r, sr_star: float = 0.0, alpha: float = 0.05) -> float:
    """Returns needed before PSR(sr_star) reaches 1 - alpha at this Sharpe, skew and kurtosis."""
    sr, _, g3, g4 = moments(r)
    return min_trl_moments(sr, g3, g4, sr_star, alpha)


def min_trl_moments(sr: float, g3: float, g4: float, sr_star: float = 0.0,
                    alpha: float = 0.05) -> float:
    """minTRL from a Sharpe ratio, skew and kurtosis."""
    if sr <= sr_star:
        return math.inf
    v = 1 - g3 * sr + (g4 - 1) / 4 * sr**2
    return 1 + v * (N.inv_cdf(1 - alpha) / (sr - sr_star)) ** 2


def annualise(sr_daily: float, index: pd.DatetimeIndex) -> float:
    """Annual Sharpe from a per-period one, using returns per calendar year in `index`."""
    years = (index[-1] - index[0]).days / 365.25
    return sr_daily * math.sqrt(len(index) / years)
