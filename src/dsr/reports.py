"""`dsr report <topic>`: each topic's numbers and charts. Every README figure is printed here."""

import json
import math
from pathlib import Path
from statistics import NormalDist

import matplotlib.pyplot as plt
import numpy as np

from dsr import plots
from dsr.stats import (
    annualise,
    dsr,
    expected_max,
    min_trl,
    min_trl_moments,
    moments,
    psr,
    psr_moments,
)
from dsr.synth import family

DATA = Path("docs/data")
Z95 = NormalDist().inv_cdf(0.95)
LAB_DAYS = 250  # trading days per year the lab assumes; editable there


def _lab_cases(k: int = 20, seed: int = 11) -> list[dict]:
    """Seeded inputs and the Python answers the lab must reproduce."""
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(k):
        u = rng.uniform
        c = {"sharpe": round(float(u(-0.5, 3)), 2), "years": round(float(u(0.5, 10)), 1),
             "skew": round(float(u(-1, 0.5)), 2), "kurt": round(float(u(3, 12)), 1),
             "trials": int(rng.choice([1, 2, 10, 50, 100, 1000])),
             "sd": round(float(u(0.1, 1)), 2), "days": LAB_DAYS}
        k_ = math.sqrt(c["days"])
        sr, n = c["sharpe"] / k_, round(c["years"] * c["days"])
        bar = expected_max(c["trials"], c["sd"] / k_)
        trl = min_trl_moments(sr, c["skew"], c["kurt"], bar)
        c |= {"psr": psr_moments(sr, n, c["skew"], c["kurt"]), "bar": bar * k_,
              "dsr": psr_moments(sr, n, c["skew"], c["kurt"], bar),
              "trl_years": None if math.isinf(trl) else trl / c["days"]}
        rows.append(c)
    return rows


def basics_chart(srs: np.ndarray, best: int, plain: float, deflated: float, out_dir: Path) -> None:
    """The 100 annual Sharpes with the plain and the deflated pass lines."""
    fig, ax = plt.subplots(figsize=(12, 4.2))
    y = np.random.default_rng(0).uniform(-1, 1, len(srs))
    ax.scatter(srs, y, s=36, color=plots.MUTED, zorder=2)
    ax.scatter(srs[best], y[best], s=64, color=plots.SERIES[1], zorder=3)
    plots.label_line_end(ax, srs[best], y[best], f"best of {len(srs)}: {srs[best]:.2f}",
                         plots.SERIES[1])
    for x, text, color in ((plain, "plain pass line", plots.SERIES[0]),
                           (deflated, "deflated pass line", plots.SERIES[2])):
        ax.axvline(x, color=color, lw=2)
        ax.annotate(text, (x, 1.25), xytext=(4, 0), textcoords="offset points", fontsize=9,
                    color=plots.TEXT, va="center")
    ax.axvline(0, color=plots.TEXT, lw=1)
    ax.set_ylim(-1.4, 1.4)
    ax.set_yticks([])
    ax.set_xlabel("Annual Sharpe ratio over 756 trading days (every strategy's true Sharpe is 0)")
    ax.set_title(f"{len(srs)} strategies with no edge: the best one passes the plain check",
                 loc="left")
    ax.grid(axis="y", visible=False)
    plots.save(fig, out_dir, "basics")


def report_basics(out_dir: Path, n_strategies: int = 100, n_days: int = 756, families: int = 200,
                  df: float = 5.0) -> dict:
    """Best of `n_strategies` lucky strategies (true Sharpe 0, t-distributed returns): the plain
    probabilistic Sharpe ratio against the deflated one, then how often each passes at 95% over
    `families` fresh families."""
    f = family(n_strategies, n_days, df=df, seed=0)
    srs = (f.mean() / f.std()).to_numpy()
    best = int(np.argmax(srs))
    r = f.iloc[:, best]
    sr, n, g3, g4 = moments(r)
    ann = annualise(1.0, f.index)  # daily → annual factor
    bar = expected_max(n_strategies, float(srs.std(ddof=1)))
    se = math.sqrt((1 - g3 * sr + (g4 - 1) / 4 * sr**2) / (n - 1))
    years = (f.index[-1] - f.index[0]).days / 365.25
    trl = min_trl(r, bar)
    passes = {"plain": 0, "deflated": 0}
    for s in range(1, families + 1):
        g = family(n_strategies, n_days, df=df, seed=s)
        gs = (g.mean() / g.std()).to_numpy()
        b = g.iloc[:, int(np.argmax(gs))]
        passes["plain"] += psr(b) >= 0.95
        passes["deflated"] += dsr(b, gs) >= 0.95
    out = {
        "strategies, years, true Sharpe": f"{n_strategies}, {years:.1f}, 0",
        "best: annual Sharpe": round(sr * ann, 2),
        "best: probabilistic Sharpe ratio vs 0": round(psr(r), 3),
        "luck bar (annual Sharpe the best of these reaches by luck)": round(bar * ann, 2),
        "best: deflated Sharpe ratio": round(dsr(r, srs), 3),
        "best: years of results needed to beat the luck bar":
            "never" if math.isinf(trl) else round(trl / n * years, 1),
        f"families where the best passes, of {families}: plain / deflated":
            f"{passes['plain']} / {passes['deflated']}",
    }
    basics_chart(srs * ann, best, Z95 * se * ann, (bar + Z95 * se) * ann, out_dir)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "basics.json").write_text(json.dumps({"numbers": out, "cases": _lab_cases()},
                                                 indent=1))
    return out


REPORTS = {"basics": report_basics}
