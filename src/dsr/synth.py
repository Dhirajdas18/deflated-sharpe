"""Strategy families with a known true Sharpe ratio: the ground truth the checks are scored on."""

import numpy as np
import pandas as pd

VOL = 0.01  # daily volatility of every synthetic strategy


def family(n_strategies: int, n_days: int, true_sr: float | np.ndarray = 0.0, rho: float = 0.0,
           df: float | None = None, seed: int = 0) -> pd.DataFrame:
    """Daily returns of `n_strategies` strategies over `n_days` business days from 2010-01-04.

    `true_sr`: daily Sharpe ratio of each (one value or one per strategy). `rho`: correlation of
    every pair, through one shared factor. `df`: Student-t shocks with that many degrees of freedom,
    scaled to unit variance (fat tails); None gives normal shocks.
    """
    rng = np.random.default_rng(seed)

    def shocks(shape):
        if df is None:
            return rng.standard_normal(shape)
        return rng.standard_t(df, shape) / np.sqrt(df / (df - 2))

    common = shocks((n_days, 1))
    x = np.sqrt(rho) * common + np.sqrt(1 - rho) * shocks((n_days, n_strategies))
    r = VOL * (np.asarray(true_sr, float) + x)
    return pd.DataFrame(r, index=pd.bdate_range("2010-01-04", periods=n_days),
                        columns=[f"s{i:03d}" for i in range(n_strategies)])
