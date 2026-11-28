import numpy as np
import pandas as pd
import pytest

from dsr.costs import round_trip
from dsr.rules import VARIANTS, name, pick_returns, signals, wide


def panel(n_days=8, seed=0):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2019-01-01", periods=n_days)
    rows = []
    for j, s in enumerate("ABCD"):
        px = 100 * np.cumprod(1 + rng.normal(0, 0.02, n_days))
        for i, d in enumerate(days):
            rows.append({"date": d, "symbol": s, "adj_open": px[i] * 0.99, "adj_close": px[i],
                         "adj_high": px[i] * 1.01, "adj_low": px[i] * 0.98,
                         "volume": 1000 + j + i, "deliv_pct": 40.0 + j, "in_uni": True})
    return pd.DataFrame(rows)


def test_reversal_picks_the_loser():
    w = wide(panel())
    s = signals(w)["ret_1"]
    t = s.index[3]
    loser = s.loc[t].idxmin()
    r = pick_returns(w, -s, k=1, style="intraday", capital=50_000)
    c1, o1 = w["adj_close"].shift(-1).loc[t], w["adj_open"].shift(-1).loc[t]
    gross = (c1 / o1 - 1)
    expect = gross[loser] - gross.mean() - round_trip(50_000, "intraday")
    assert r.loc[t] == pytest.approx(expect)


def test_overnight_pays_only_for_changed_picks():
    w = wide(panel())
    const = pd.DataFrame(np.tile([4.0, 3, 2, 1], (8, 1)), index=w["adj_close"].index,
                         columns=w["adj_close"].columns)  # always picks A
    r = pick_returns(w, const, k=1, style="overnight", capital=50_000)
    o1, o2 = w["adj_open"].shift(-1), w["adj_open"].shift(-2)
    g = (o2 / o1 - 1)
    ex = g["A"] - g.mean(axis=1)
    assert r.iloc[0] == pytest.approx(ex.iloc[0] - round_trip(50_000, "delivery"))  # first buy
    assert r.iloc[2] == pytest.approx(ex.iloc[2])  # held: no cost


def test_intraday_pays_every_day():
    w = wide(panel())
    const = pd.DataFrame(np.tile([4.0, 3, 2, 1], (8, 1)), index=w["adj_close"].index,
                         columns=w["adj_close"].columns)
    r = pick_returns(w, const, k=1, style="intraday", capital=50_000)
    g = w["adj_close"].shift(-1) / w["adj_open"].shift(-1) - 1
    assert r.iloc[2] == pytest.approx(g["A"].iloc[2] - g.mean(axis=1).iloc[2]
                                      - round_trip(50_000, "intraday"))


def test_signals_ignore_the_future():
    p = panel(12)
    a = signals(wide(p))
    late = p["date"] > p["date"].unique()[6]
    p.loc[late, ["adj_open", "adj_close", "adj_high", "adj_low", "volume", "deliv_pct"]] *= 3
    b = signals(wide(p))
    for k in a:
        pd.testing.assert_frame_equal(a[k].iloc[:7], b[k].iloc[:7])


def test_variants():
    assert len(VARIANTS) == 136
    assert len({name(*v) for v in VARIANTS}) == 136


def test_too_few_picks_is_nan():
    w = wide(panel())
    w["in_uni"].iloc[2, 1:] = False  # only one stock in the universe on day 2
    s = signals(w)["ret_1"]
    r = pick_returns(w, s, k=2, style="intraday")
    assert np.isnan(r.iloc[2]) and not np.isnan(r.iloc[3])


def test_slippage_passed_through():
    w = wide(panel())
    s = signals(w)["ret_1"]
    a = pick_returns(w, s, k=1, style="intraday", slippage=0.0)
    b = pick_returns(w, s, k=1, style="intraday", slippage=0.001)
    assert (a - b).dropna().round(12).eq(0.002).all()
