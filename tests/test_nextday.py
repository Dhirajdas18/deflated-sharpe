import numpy as np
import pandas as pd
import pytest

from dsr.nextday import next_day_returns, random_pick_excess


def panel():
    days = pd.bdate_range("2019-01-01", periods=5)
    rows = []
    for j, s in enumerate("ABC"):
        for i, d in enumerate(days):
            rows.append({"date": d, "symbol": s, "adj_open": 100 + 10 * j + i,
                         "adj_close": 101 + 10 * j + i, "close": 50 * (j + 1), "in_uni": True})
    return pd.DataFrame(rows)


def test_next_day_returns_formula():
    r = next_day_returns(panel())
    a = r.xs("A", level="symbol")
    assert a["overnight"].iloc[0] == pytest.approx(102 / 101 - 1)  # open t+2 / open t+1
    assert a["intraday"].iloc[0] == pytest.approx(102 / 101 - 1)  # close t+1 / open t+1
    assert np.isnan(a["overnight"].iloc[-2]) and np.isnan(a["intraday"].iloc[-1])
    price = r.index.get_level_values("symbol").map({"A": 50, "B": 100, "C": 150})
    assert (r["price"] == price).all()


def test_excess_of_all_stocks_is_zero():
    r = next_day_returns(panel())
    e = random_pick_excess(r, 3, "intraday", seed=0)
    assert np.allclose(e, 0)
    assert len(e) == 4
