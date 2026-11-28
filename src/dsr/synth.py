"""Strategy families with a known true Sharpe ratio: the ground truth the checks are scored on."""

import numpy as np
import pandas as pd

VOL = 0.01  # daily volatility of every synthetic strategy


def family(n_strategies: int, n_days: int, true_sr: float | np.ndarray = 0.0, rho: float = 0.0,
           df: float | None = None, seed: int = 0, ar: float = 0.0,
           skew: bool = False, groups: int = 1, rho_group: float = 0.0) -> pd.DataFrame:
    """Daily returns of `n_strategies` strategies over `n_days` business days from 2010-01-04.

    `true_sr`: daily Sharpe ratio of each (one value or one per strategy). `rho`: correlation of
    every pair, through one shared factor. `groups`, `rho_group`: tries split into equal blocks
    that share one more factor each (near-copies of one idea). `df`: Student-t shocks with that
    many degrees of freedom, scaled to unit variance (fat tails); None gives normal shocks. `ar`:
    shocks follow AR(1) with this coefficient, still unit variance. `skew`: negatively skewed
    shocks, −(χ²₄ − 4)/√8 (skew −√2).
    """
    if rho + rho_group > 1:
        raise ValueError("rho + rho_group must be at most 1")
    if df is not None and skew:
        raise ValueError("choose fat tails (df) or skew, not both")
    rng = np.random.default_rng(seed)

    def shocks(shape):
        if df is not None:
            e = rng.standard_t(df, shape) / np.sqrt(df / (df - 2))
        elif skew:
            e = -(rng.chisquare(4, shape) - 4) / np.sqrt(8)
        else:
            e = rng.standard_normal(shape)
        if ar:
            e = e * np.sqrt(1 - ar**2)
            e[0] /= np.sqrt(1 - ar**2)  # start in the stationary distribution
            for t in range(1, len(e)):
                e[t] += ar * e[t - 1]
        return e

    common = shocks((n_days, 1))
    shared = 0.0
    if rho_group:  # drawn only when used, so families without groups keep their old draws
        block = np.arange(n_strategies) * groups // n_strategies  # equal blocks of tries
        shared = shocks((n_days, groups))[:, block]
    x = (np.sqrt(rho) * common + np.sqrt(rho_group) * shared
         + np.sqrt(1 - rho - rho_group) * shocks((n_days, n_strategies)))
    r = VOL * (np.asarray(true_sr, float) + x)
    return pd.DataFrame(r, index=pd.bdate_range("2010-01-04", periods=n_days),
                        columns=[f"s{i:03d}" for i in range(n_strategies)])
