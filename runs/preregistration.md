# Pre-registration: next-day rule search (finding 5)

Written 28 Nov 2026, after the 2014-2019 search and before any lake row after 31 Dec 2019 was read
for this search. The two check windows are read once, by `dsr report check`, into `runs/check.json`.

## The search (2014-01-06 to 2019-12-31, ₹50,000 a day)
136 variants: 17 signals known at day t's close (return over 1, 2, 3, 5, 10, 20, 60, 120, 250 days; opening
gap; volume and delivery % against their previous 5- and 20-day means; close against the 250-day high; day
range; close location) × sign × top 5 or 10 × intraday or overnight. Daily return of the picks minus the
equal-weight top-200 basket traded the same way, after Zerodha charges (28 Nov 2026) and 0.05% slippage a
side; intraday pays a round trip every day, overnight only for picks that change.

## Result in the pick zone
- Winner (highest annual Sharpe after costs): **ret_250+ top5 overnight**, annual Sharpe 0.20.
- Gate (daily Sharpe above standard error × Φ⁻¹(0.95^(1/136))): luck bar 1.38, **fail**.
- 1 of 136 variants is positive after costs.

## Checks, fixed now
Windows: 2020-01-01 to 2022-12-31, and 2023-01-01 to 2025-11-26 (2023-2025 was looked at for other
purposes in earlier work; stated as a caveat).
- **Held up** in a window: the winner's mean daily net excess return is above 0 there.
- Reported, not pass/fail: the winner's annual Sharpe there; Spearman correlation of the 136 pick-zone
  Sharpes with the window's; how many of the pick-zone top 10 stay positive; how many of 136 are positive.
- The gate already failed, so the winner is not a candidate to trade whatever the checks show. Every
  result is published.
