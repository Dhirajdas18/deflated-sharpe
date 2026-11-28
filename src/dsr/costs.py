"""What one next-day round trip (buy, then sell) costs on Zerodha, as a share of the amount traded.

Rates read from zerodha.com/charges on RATES_DATE; they change, so check the broker before relying
on them. The DP charge applies to delivery sales, including buy-today-sell-tomorrow (Zerodha
support, "Why is the DP charge applied for BTST trades?", settlement change of 3 June 2021), and
not to intraday trades, where no shares are delivered.
"""

RATES_DATE = "2026-11-28"
STYLES = ("delivery", "intraday")
EXCHANGE = 0.0000307  # NSE transaction charge
SEBI = 10 / 1e7  # ₹10 per crore
GST = 0.18  # on brokerage, transaction and SEBI charges
RATES = {
    "delivery": {"stt_buy": 0.001, "stt_sell": 0.001, "stamp": 0.00015, "dp": 15.34},
    "intraday": {"stt_buy": 0.0, "stt_sell": 0.00025, "stamp": 0.00003, "dp": 0.0},
}


def _brokerage(notional: float, style: str) -> float:
    return min(0.0003 * notional, 20.0) if style == "intraday" else 0.0


def round_trip(notional: float, style: str, slippage: float = 0.0005) -> float:
    """Charges plus slippage for buying and then selling `notional` rupees of one stock, as a share
    of `notional`. `slippage`: fill this share worse than the quoted price, each side."""
    if style not in RATES:
        raise ValueError(f"style must be one of {STYLES}, got {style!r}")
    r = RATES[style]
    fees = 2 * ((_brokerage(notional, style) + (EXCHANGE + SEBI) * notional) * (1 + GST))
    rupees = fees + (r["stt_buy"] + r["stt_sell"] + r["stamp"]) * notional + r["dp"]
    return rupees / notional + 2 * slippage
