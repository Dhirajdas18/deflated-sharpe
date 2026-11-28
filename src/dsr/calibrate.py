"""How often the deflated Sharpe check passes the best of N strategies with a known truth."""

from statistics import NormalDist

import numpy as np
import pandas as pd

from dsr.stats import dsr, psr
from dsr.synth import family

N = NormalDist()


def quantile_bar(n_trials: int, sd: float, q: float = 0.95) -> float:
    """Sharpe the best of `n_trials` independent no-edge variants stays below with chance `q`."""
    return sd * N.inv_cdf(q ** (1 / max(n_trials, 1)))


def simulate(n_trials: int, n_days: int, reps: int, edge: float = 0.0, seed: int = 0,
             **family_kw) -> pd.DataFrame:
    """One row per fresh family: the best variant's deflated and plain Sharpe checks, whether it
    clears the quantile bar, and (with `edge` > 0) whether it is the one real strategy, column 0,
    whose daily Sharpe is `edge`; the others have none."""
    true = np.zeros(n_trials)
    true[0] = edge
    rows = []
    for k in range(reps):
        f = family(n_trials, n_days, true_sr=true, seed=seed * 1_000_003 + k, **family_kw)
        srs = (f.mean() / f.std()).to_numpy()
        best = int(np.argmax(srs))
        r = f.iloc[:, best]
        rows.append({"dsr": dsr(r, srs), "psr": psr(r),
                     "qbar_pass": bool(srs[best] > quantile_bar(n_trials, float(srs.std(ddof=1)))),
                     "picked_real": bool(edge > 0 and best == 0)})
    return pd.DataFrame(rows)
