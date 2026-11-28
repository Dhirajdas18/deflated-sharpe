import pytest

from dsr.costs import round_trip


def test_delivery_small_order_dp_dominates():
    # 0.2% STT + 0.015% stamp + ₹15.34 DP + transaction, SEBI and GST on them
    assert round_trip(1000, "delivery", 0) == pytest.approx(17.5648 / 1000, rel=1e-4)


def test_delivery_matches_backtest_engine():
    # backtest-engine ac0f896, CostModel(slippage=0): (buy_cost + sell_cost) / notional at ₹1 lakh
    assert round_trip(1e5, "delivery", 0) == pytest.approx(0.002378212, rel=1e-9)


def test_intraday_small_order():
    assert round_trip(1000, "intraday", 0) == pytest.approx(1.0628 / 1000, rel=1e-3)


def test_intraday_brokerage_capped():
    big, small = round_trip(2e5, "intraday", 0), round_trip(5e4, "intraday", 0)
    # ₹2 lakh: brokerage ₹20 a side (cap), 0.02% of notional; ₹50,000: 0.03% a side
    assert big * 2e5 - small * 5e4 * 4 == pytest.approx(40 * 1.18 - 4 * 30 * 1.18, rel=1e-6)


def test_slippage_adds_both_sides():
    extra = round_trip(5e4, "intraday", 0.001) - round_trip(5e4, "intraday", 0)
    assert extra == pytest.approx(0.002)


def test_unknown_style():
    with pytest.raises(ValueError):
        round_trip(1000, "futures")
