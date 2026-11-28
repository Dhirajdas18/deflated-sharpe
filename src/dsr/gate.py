"""The check to run before trusting a rule picked from a search (findings 2-6).

Pass when the chosen rule's daily Sharpe is above its own Sharpe standard error × Φ⁻¹(0.95^(1/N)),
N = every variant tried. Give it returns after costs; compare to a benchmark first if the rules all
hold the market. Beside the verdict it prints the deflated Sharpe ratio, the deflated level that
really gives 5% (0.763), the Li–Ji count of tries, and how long to paper-trade before looking once.
"""

import argparse
import math
import warnings

import pandas as pd

from dsr.calibrate import quantile_bar
from dsr.stats import annualise, dsr, min_trl_moments, moments
from dsr.trials import n_liji, sr_se

CALIBRATED_DSR = 0.763  # deflated Sharpe ratio that lets ~5% of no-edge winners through (finding 2)


def gate(returns: pd.DataFrame, chosen: str | None = None, months: int = 36) -> dict:
    """`returns`: daily returns after costs, one column per variant tried, dates as the index.
    `chosen`: the variant to judge (default: highest Sharpe). `months`: monthly looks planned."""
    sd = returns.std()
    live = returns.columns[(sd > 1e-12) & returns.count().ge(3)]  # flat or empty still count
    if len(live) < returns.shape[1]:
        warnings.warn(f"{returns.shape[1] - len(live)} flat or empty columns: counted as tries, "
                      "not judged", stacklevel=2)
    srs = returns[live].mean() / sd[live]
    chosen = str(srs.idxmax()) if chosen is None else chosen
    if chosen not in returns:
        raise ValueError(f"{chosen!r} is not one of the {returns.shape[1]} variants")
    r = returns[chosen].dropna()
    n_tries = returns.shape[1]
    sr, n, g3, g4 = moments(r)
    se = sr_se(r)
    bar = quantile_bar(n_tries, se)
    ann = annualise(1.0, r.index)
    per_year = ann**2  # returns per calendar year
    alpha = 1 - 0.95 ** (1 / n_tries)
    trl = min_trl_moments(sr, g3, g4, 0.0, alpha)
    corr = returns.corr().fillna(0).to_numpy()
    return {"chosen": chosen, "n_tries": n_tries, "days": n, "sharpe": sr * ann, "bar": bar * ann,
            "pass": bool(sr > bar), "dsr": dsr(r, srs.to_numpy()),
            "dsr_calibrated_pass": bool(dsr(r, srs.to_numpy()) >= CALIBRATED_DSR),
            "n_liji": n_liji(corr), "review_days": None if math.isinf(trl) else math.ceil(trl),
            "review_years": None if math.isinf(trl) else trl / per_year,
            "monthly_psr": 1 - 0.05 / months}


def format_gate(g: dict) -> str:
    review = ("never at this Sharpe" if g["review_days"] is None else
              f"{g['review_days']} trading days (~{g['review_years']:.1f} years), then look once")
    return "\n".join([
        f"{'PASS' if g['pass'] else 'FAIL'}: {g['chosen']}, best of {g['n_tries']} variants "
        f"over {g['days']} days",
        f"annual Sharpe {g['sharpe']:.2f} vs luck bar {g['bar']:.2f} (all {g['n_tries']} tries, "
        "own standard error)",
        f"deflated Sharpe ratio {g['dsr']:.3f} (calibrated level {CALIBRATED_DSR}: "
        f"{'above' if g['dsr_calibrated_pass'] else 'below'}); Li–Ji count {g['n_liji']:.0f}",
        f"paper review length: {review}; or monthly, trust only at PSR ≥ {g['monthly_psr']:.4f}",
    ])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="dsr gate", description=__doc__.splitlines()[0])
    p.add_argument("csv", help="first column dates, then one column of daily returns per variant")
    p.add_argument("--chosen")
    p.add_argument("--months", type=int, default=36)
    a = p.parse_args(argv)
    df = pd.read_csv(a.csv, index_col=0)
    try:
        df.index = pd.to_datetime(df.index)
    except (ValueError, TypeError) as e:
        p.error(f"first column must be dates: {e}")
    print(format_gate(gate(df.astype(float), a.chosen, a.months)))
    return 0


