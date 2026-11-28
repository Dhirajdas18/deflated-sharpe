"""Next-day returns of the point-in-time top 200: a signal on day t's close is traded on day t+1."""

import numpy as np
import pandas as pd

from dsr.data import PICK_END, START, read_panel


def load(end: str = PICK_END, lake_dir=None) -> pd.DataFrame:
    cols = ["date", "symbol", "adj_open", "adj_close", "close", "in_uni"]
    p = read_panel(cols, lake_dir, end)
    return p[p["date"] >= pd.Timestamp(START)]


def next_day_returns(panel: pd.DataFrame) -> pd.DataFrame:
    """Per (signal date t, symbol) of stocks in the top 200 on t: `overnight` buys at t+1's open and
    sells at t+2's open (delivery); `intraday` buys at t+1's open and sells at its close; `price` is
    t's raw close (what one share costs)."""
    w = {c: panel.pivot(index="date", columns="symbol", values=c)
         for c in ("adj_open", "adj_close", "close", "in_uni")}
    o1, o2, c1 = w["adj_open"].shift(-1), w["adj_open"].shift(-2), w["adj_close"].shift(-1)
    out = pd.DataFrame({"overnight": (o2 / o1 - 1).stack(future_stack=True),
                        "intraday": (c1 / o1 - 1).stack(future_stack=True),
                        "price": w["close"].stack(future_stack=True),
                        "in_uni": w["in_uni"].fillna(False).astype(bool).stack(future_stack=True)})
    return out[out["in_uni"]].drop(columns="in_uni")


def random_pick_excess(rets: pd.DataFrame, k: int, style: str, seed: int = 0) -> pd.Series:
    """Daily return of k random stocks, equal weight, minus the equal-weight top-200 basket."""
    rng = np.random.default_rng(seed)
    out = {}
    for d, x in rets[style].dropna().groupby(level="date"):
        v = x.to_numpy()
        out[d] = v[rng.choice(len(v), min(k, len(v)), replace=False)].mean() - v.mean()
    return pd.Series(out, name=f"{style}_k{k}")
