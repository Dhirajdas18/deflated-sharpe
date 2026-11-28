"""Paper trading: the plain Sharpe check run every day on a growing track record, and what checking
often does to how often a no-edge rule gets trusted."""

from statistics import NormalDist

import numpy as np

MIN_DAYS = 20  # too few returns for skew and kurtosis before this
_cdf = np.vectorize(NormalDist().cdf)


def running_psr(r: np.ndarray) -> np.ndarray:
    """PSR vs 0 of the first n returns, for each day n (rows) and path (columns); NaN before day 20.
    Same moments as `dsr.stats.moments`: sample std for the Sharpe, population skew and kurtosis."""
    r = np.asarray(r, float)
    n = np.arange(1, len(r) + 1)[:, None]
    s1, s2, s3, s4 = (np.cumsum(r**p, axis=0) for p in (1, 2, 3, 4))
    m = s1 / n
    m2 = s2 / n - m**2
    m3 = s3 / n - 3 * m * s2 / n + 2 * m**3
    m4 = s4 / n - 4 * m * s3 / n + 6 * m**2 * s2 / n - 3 * m**4
    with np.errstate(divide="ignore", invalid="ignore"):
        sr = m / np.sqrt(m2 * n / (n - 1))
        g3, g4 = m3 / m2**1.5, m4 / m2**2
        z = sr * np.sqrt(n - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr**2)
    out = _cdf(z)
    out[: MIN_DAYS - 1] = np.nan
    return out


def first_trust(psr_path: np.ndarray, looks: np.ndarray, threshold: float) -> np.ndarray:
    """Per path, the first day among `looks` whose PSR reaches `threshold`; −1 if none."""
    hit = np.nan_to_num(psr_path[looks]) >= threshold
    first = np.argmax(hit, axis=0)
    return np.where(hit.any(axis=0), looks[first], -1)
