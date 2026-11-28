"""How often the deflated Sharpe check passes the best of N strategies with a known truth."""

from statistics import NormalDist

import numpy as np
import pandas as pd

from dsr.stats import dsr, psr
from dsr.synth import family
from dsr.trials import n_clusters, n_liji, n_participation, sr_se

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


# Ways to set the luck bar's count of tries and spread: (count, spread from the tries' Sharpes or
# from the best's own standard error)
COUNTS = {"raw_spread": ("raw", "spread"), "raw": ("raw", "se"),
          "participation": ("participation", "se"), "liji": ("liji", "se"),
          "clusters": ("clusters", "se")}


def simulate_counts(n_trials: int, n_days: int, reps: int, edge: float = 0.0, seed: int = 0,
                    edge_cols: int = 1, **family_kw) -> pd.DataFrame:
    """As `simulate`, for each way in COUNTS: whether the best clears the 95% quantile bar
    (`pass_<way>`) and the count of tries it used (`n_<way>`). With `edge` > 0, the first
    `edge_cols` columns (one idea's variants) carry it; `picked_real`: the best is one of them."""
    true = np.zeros(n_trials)
    true[:edge_cols] = edge
    rows = []
    for k in range(reps):
        f = family(n_trials, n_days, true_sr=true, seed=seed * 1_000_003 + k, **family_kw)
        srs = (f.mean() / f.std()).to_numpy()
        best = int(np.argmax(srs))
        corr = np.corrcoef(f.to_numpy(), rowvar=False)
        n = {"raw": n_trials, "participation": n_participation(corr), "liji": n_liji(corr),
             "clusters": n_clusters(corr)}
        sd = {"spread": float(srs.std(ddof=1)), "se": sr_se(f.iloc[:, best])}
        row = {"picked_real": bool(edge > 0 and best < edge_cols)}
        for way, (cnt, spr) in COUNTS.items():
            row[f"n_{way}"] = n[cnt]
            row[f"pass_{way}"] = bool(srs[best] > quantile_bar(round(n[cnt]), sd[spr]))
        rows.append(row)
    return pd.DataFrame(rows)
