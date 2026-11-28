"""How many separate tries a set of correlated variants is worth (effective number of trials)."""

import math

import numpy as np

from dsr.stats import moments


def n_participation(corr) -> float:
    """(Σλ)² / Σλ² of the correlation eigenvalues: N for independent tries, 1 for copies."""
    lam = np.clip(np.linalg.eigvalsh(np.asarray(corr, float)), 0, None)
    return float(lam.sum() ** 2 / (lam**2).sum())


def n_liji(corr) -> float:
    """Li & Ji (2005): each eigenvalue counts 1 if at least 1, plus its fractional part."""
    lam = np.clip(np.linalg.eigvalsh(np.asarray(corr, float)), 0, None)
    return float(((lam >= 1) + lam - np.floor(lam)).sum())


def n_clusters(corr, cut: float = 0.5) -> int:
    """Groups left after average-linkage merging while two groups correlate above `cut`."""
    c = np.asarray(corr, float)
    n = len(c)
    size = np.ones(n)
    s = c.copy()  # sum of pairwise correlations between groups
    np.fill_diagonal(s, -np.inf)
    alive = np.ones(n, bool)
    for _ in range(n - 1):
        avg = s / np.outer(size, size)
        avg[~alive] = -np.inf
        avg[:, ~alive] = -np.inf
        i, j = np.unravel_index(np.argmax(avg), avg.shape)
        if avg[i, j] <= cut:
            break
        s[i] += s[j]  # merge j into i
        s[:, i] = s[i]
        s[i, i] = -np.inf
        size[i] += size[j]
        alive[j] = False
    return int(alive.sum())


def sr_se(r) -> float:
    """Standard error of a daily Sharpe ratio, allowing for skew and fat tails."""
    sr, n, g3, g4 = moments(r)
    return math.sqrt((1 - g3 * sr + (g4 - 1) / 4 * sr**2) / (n - 1))
