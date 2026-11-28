"""Next-day rules: a signal known at day t's close picks the top k of the top-200 stocks, traded on
day t+1 (intraday: open to close; overnight: open to the next open). Returns are net of costs and in
excess of the equal-weight top-200 basket traded the same way."""

import numpy as np
import pandas as pd

from dsr.costs import round_trip
from dsr.data import read_panel

COLS = ["adj_open", "adj_close", "adj_high", "adj_low", "volume", "deliv_pct", "in_uni"]
CAPITAL = 50_000
LAGS = (1, 2, 3, 5, 10, 20, 60, 120, 250)
SIGNALS = [f"ret_{n}" for n in LAGS] + ["gap", "volume_5", "volume_20", "delivery_5",
                                         "delivery_20", "near_high", "range", "close_location"]
VARIANTS = [(s, sign, k, style) for s in SIGNALS for sign in (1, -1) for k in (5, 10)
            for style in ("intraday", "overnight")]


def name(signal: str, sign: int, k: int, style: str) -> str:
    return f"{signal}{'+' if sign > 0 else '-'} top{k} {style}"


def load(end: str, lake_dir=None) -> pd.DataFrame:
    """Lake rows up to `end` from its first day (lookbacks need 2013)."""
    return read_panel(["date", "symbol", *COLS], lake_dir, end)


def wide(panel: pd.DataFrame) -> dict[str, pd.DataFrame]:
    w = {c: panel.pivot(index="date", columns="symbol", values=c) for c in COLS}
    for c in COLS[:-1]:  # the lake stores nullable numbers; plain floats with NaN from here
        w[c] = w[c].astype("Float64").astype(float)
    w["in_uni"] = w["in_uni"].astype("boolean").fillna(False).astype(bool)
    return w


def signals(w: dict) -> dict[str, pd.DataFrame]:
    """Each stock's score at day t's close, from data up to then only."""
    c, o, hi, lo = w["adj_close"], w["adj_open"], w["adj_high"], w["adj_low"]
    s = {f"ret_{n}": c / c.shift(n) - 1 for n in LAGS}
    s["gap"] = o / c.shift(1) - 1
    for n in (5, 20):  # raw volume: split and bonus days show false spikes (8 of 136 variants)
        s[f"volume_{n}"] = w["volume"] / w["volume"].shift(1).rolling(n).mean()
        s[f"delivery_{n}"] = w["deliv_pct"] - w["deliv_pct"].shift(1).rolling(n).mean()
    s["near_high"] = c / c.rolling(250).max()
    s["range"] = (hi - lo) / c
    s["close_location"] = (c - lo) / (hi - lo).where(hi > lo)
    return s


def pick_returns(w: dict, score: pd.DataFrame, k: int, style: str,
                 capital: float = CAPITAL, costs: bool = True,
                 slippage: float = 0.0005) -> pd.Series:
    """Daily net excess return of the top `k` by `score` among top-200 stocks with a return.
    Eligibility needs t+1 (and t+2) prices to exist, a slight look-ahead that only drops stocks
    suspended the next day (rare). Days with fewer than k eligible stocks: NaN."""
    o1 = w["adj_open"].shift(-1)
    g = (w["adj_close"].shift(-1) if style == "intraday" else w["adj_open"].shift(-2)) / o1 - 1
    ok = w["in_uni"] & g.notna() & score.notna()
    sc = score.where(ok).to_numpy()
    gv = g.where(ok).to_numpy()
    n_ok = ok.sum(axis=1).to_numpy()
    order = np.argsort(-np.nan_to_num(sc, nan=-np.inf), axis=1)[:, :k]
    picks = np.zeros(sc.shape, bool)
    np.put_along_axis(picks, order, True, axis=1)
    picks &= ok.to_numpy()
    basket = np.where(ok, gv, 0).sum(axis=1) / np.maximum(n_ok, 1)
    gross = np.where(picks, gv, 0).sum(axis=1) / k - basket
    st = "delivery" if style == "overnight" else style
    rt = round_trip(capital / k, st, slippage) if costs else 0.0
    if style == "intraday":
        cost = np.full(len(gross), rt)
    else:  # pay only for picks that change; a held stock rolls to the next open for free
        prev = np.vstack([np.zeros((1, picks.shape[1]), bool), picks[:-1]])
        cost = rt * (picks & ~prev).sum(axis=1) / k
    out = np.where(n_ok >= k, gross - cost, np.nan)
    return pd.Series(out, index=score.index)


def variant_returns(w: dict, start: str, end: str, costs: bool = True,
                    slippage: float = 0.0005) -> pd.DataFrame:
    """Every variant's daily excess return (net of costs unless `costs` is False) for signal dates
    in [start, end]."""
    sig = signals(w)
    cols = {name(*v): pick_returns(w, v[1] * sig[v[0]], v[2], v[3], costs=costs, slippage=slippage)
            for v in VARIANTS}
    out = pd.DataFrame(cols)
    return out.loc[pd.Timestamp(start):pd.Timestamp(end)]
