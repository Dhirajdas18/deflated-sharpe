# Deflated Sharpe Ratio

[![CI](https://github.com/Dhirajdas18/deflated-sharpe/actions/workflows/ci.yml/badge.svg)](https://github.com/Dhirajdas18/deflated-sharpe/actions/workflows/ci.yml)
[![Dashboard](https://github.com/Dhirajdas18/deflated-sharpe/actions/workflows/pages.yml/badge.svg)](https://dhirajdas18.github.io/deflated-sharpe/)

Is the best backtest real, or the luckiest of many tries? The deflated Sharpe ratio, tested on strategies
with a known answer, a fair count of tries when variants are near-copies, and next-day rules on NSE stocks
checked after Zerodha costs (local bhavcopy archive to Nov 2025; only derived results are committed).

**Live Sharpe lab: [dhirajdas18.github.io/deflated-sharpe](https://dhirajdas18.github.io/deflated-sharpe/)**,
enter a Sharpe ratio, a track record and the number of variants tried, and see whether it beats luck.

## Features

- [x] Probabilistic and deflated Sharpe ratio and minimum track record length, written from scratch
- [x] Calibration: how often "deflated Sharpe ratio ≥ 0.95" passes a strategy with no edge
- [x] A fair count of tries when the variants are near-copies of each other
- [x] Next-day trading costs in India: overnight delivery against intraday
- [x] A search over next-day rules on NSE stocks, checked once on later years
- [x] How many days of paper results a next-day rule needs before it can be believed
- [x] What to use: one check to run before trusting any short-term rule (`dsr gate`)

## Findings

### 1. The best of 100 strategies with no edge passes the plain check 199 times in 200, the deflated one never

<a href="docs/img/basics.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/basics.png"><img src="docs/img/basics.gif" alt="Annual Sharpe ratios of 100 strategies with no edge; the best one, 1.22, clears the plain pass line but not the deflated one" width="720"></picture></a>

100 synthetic strategies, 756 trading days each (2.9 years), daily returns with fat tails (Student t, 5
degrees of freedom) and a true Sharpe ratio of exactly 0. The best one is picked by its Sharpe ratio. The
plain check (probabilistic Sharpe ratio) asks whether its true Sharpe is above 0; the deflated check asks
whether it is above the luck bar, the Sharpe the best of 100 no-edge strategies reaches by chance. Then
the same is repeated on 200 fresh families.

- **The best of 100 looks like a real edge.** Annual Sharpe 1.22; the plain check puts the chance of a
  true Sharpe above 0 at 0.981.
- **It sits right at the luck bar.** The best of 100 no-edge strategies reaches 1.27 by chance; the
  deflated check gives 0.467, and no length of track record at this Sharpe would pass it.
- **Across 200 families the plain check is fooled every time but once.** The best passes the plain check
  in 199 of 200 families and the deflated check in 0 of 200.
- **0 of 200 may be too strict.** At 95% about 5% false passes are expected; whether the deflated check
  is calibrated, and what threshold gives 5%, is the next finding.

### 2. "Deflated Sharpe ≥ 0.95" lets through 0–1 lucky winners in 400, not 20: about 0.76 is the real 95% check

<a href="docs/img/calibration.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/calibration.png"><img src="docs/img/calibration.gif" alt="Share of no-edge searches whose best strategy passes, by kind of search: the deflated check at 0.95 almost never, the 95% quantile bar near 5% unless the tries are correlated" width="720"></picture></a>

For each kind of search, 400 fresh families of no-edge strategies (756 trading days unless named; 100
tries for the harder cases): fat tails, negative skew, autocorrelated returns, 1 or 10 years of results, and
tries correlated with each other. In each family the best strategy is picked and checked. A fair 95% check
passes it in about 20 of 400 (chance alone gives roughly 11 to 29). Beside the deflated check is a second
bar: the Sharpe the best of N independent no-edge tries stays below 95% of the time,
spread × Φ⁻¹(0.95^(1/N)). Power: one real strategy among 100, the rest no edge, fat tails, 2.9 years.

- **The 0.95 check is far stricter than it says.** With independent tries the best no-edge strategy
  passed in 0 or 1 of 400 families in every case, against the 20 a 95% check allows.
- **A deflated Sharpe of about 0.76 is the real 95% level.** The value that lets 20 of 400 through ran from
  0.724 to 0.795 across tries, tails, skew, autocorrelation and track length (median 0.763).
- **The quantile bar gets close to 5% without simulating.** It was fooled 9 to 28 times in 400 in those
  same cases.
- **Being too strict hides real edges.** A real annual Sharpe of 2 was picked as the best in 314 of 400
  families; the 0.95 check confirmed 72, the 0.763 level 212 and the quantile bar 204. At a real Sharpe of
  1 it was picked in 98 and confirmed in 3, 22 and 20: three years is too short to find it among 100 tries.
- **Correlated tries break the quantile bar and the 0.76 level.** With tries correlated 0.5 and 0.9 the
  quantile bar was fooled 100 and 150 times in 400, and a deflated Sharpe of 0.907 and 0.913 was needed for
  5%. The deflated check at 0.95 stayed under 5% (8 and 10). Counting correlated tries is the next finding.

### 3. Near-copy tries: count them all, but measure luck with the best one's standard error

<a href="docs/img/trials.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/trials.png"><img src="docs/img/trials.gif" alt="Share of no-edge searches fooled by the 95% quantile bar for five ways to count tries, across independent, one-idea and grouped searches" width="720"></picture></a>

Same test as finding 2, now with correlated tries: 100 tries, 756 trading days, 400 searches per case.
The tries are one idea correlated 0.5 or 0.9, or groups of near-copies (10 ideas × 10 copies correlated
0.9, 20 × 5 at 0.7, and the 10 × 10 case with fat tails). The 95% quantile bar needs a count of tries and a
spread. Five ways to set them are tested: all tries with the spread of their Sharpes (finding 2); all tries
with the standard error of the best one's Sharpe; and three smaller counts from the tries' correlations
(eigenvalue participation, Li–Ji, clusters above 0.5), each with that standard error. Power: one real idea
(all 10 of its copies carry the edge) among 10 ideas, fat tails.

- **The tries' own spread fails when they share a move.** With one idea correlated 0.9 the best passed in
  178 of 400 searches (target 20). Changing only the spread to the best one's standard error: 2 of 400.
- **All tries with the standard error never went above 22 of 400.** It is the only way that stayed near or
  below 5% in every case (2 to 22).
- **Smaller counts buy power but are fooled more.** The eigenvalue and cluster counts were fooled up to
  103 and 85 times in 400; Li–Ji up to 36 (fat tails, grouped).
- **Even so, the honest way catches most real Sharpe-2 ideas.** A real idea of annual Sharpe 2 was picked
  in 383 of 400 searches and confirmed in 286 (Li–Ji 334, clusters 354). At Sharpe 1 it was picked in
  242 and confirmed in 52.

### 4. A next-day trade costs about 0.2% intraday and 0.34–1.86% overnight: 51–117% of the stake a year at ₹50,000

<a href="docs/img/costs.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/costs.png"><img src="docs/img/costs.gif" alt="Cost of one next-day round trip by amount: overnight 0.34% to 1.86%, intraday 0.18% to 0.21%" width="720"></picture></a>

One round trip is a buy at the next day's open and a sale at the following open (overnight, which is a
delivery trade) or at the same day's close (intraday). Costs are Zerodha's charges as listed on 28 Nov
2026 plus 0.05% slippage each way. The DP charge (₹15.34 per stock sold) applies to the overnight sale,
which Zerodha [charges on buy-today-sell-tomorrow trades too](https://support.zerodha.com/category/account-opening/getting-started/charges/articles/dp-charges-for-btst-trades),
and not to intraday. The
amounts are ₹1,000 in one stock, ₹50,000 in 1 or 5, and ₹5 lakh in 5 or 10. A yearly figure assumes every
pick is replaced every trading day. To turn a cost into a Sharpe ratio, the daily spread of k random top-200
stocks against the equal-weight top-200 basket is measured on 2014-2019 (246 trading days a year).

- **Small overnight trades are eaten by the fixed DP charge.** ₹1,000 overnight costs 1.86% a round trip;
  ₹50,000 in 5 stocks 0.48%; ₹5 lakh in 5 stocks 0.34%.
- **Intraday costs about 0.2% at every size, half of it slippage.** 0.21% from ₹1,000 to ₹50,000
  (0.11% without slippage), 0.18% at ₹1 lakh a stock, where the ₹20 brokerage cap starts to help.
- **Trading every day multiplies it.** ₹50,000 in 5 stocks, replaced daily, pays 51% of the money a year
  intraday and 117% overnight.
- **So a rule needs a large edge before it starts.** ₹50,000 in 5 stocks needs an annual Sharpe of 3.5
  against the basket before costs just to break even intraday (7.4 overnight); add the luck bar for 100 tries
  over 3 years (1.9) and it needs 5.35 to pass.
- **₹1,000 limits what can be bought.** On 23.8% of stock-days in the top 200 one share cost more than
  ₹1,000.

### 5. 136 next-day rules: 38 beat the market before costs, 1 after; it failed the luck bar and later faded

<a href="docs/img/search.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/search.png"><img src="docs/img/search.gif" alt="Annual Sharpe of 136 next-day rules on 2014-2019, before costs up to 2.03, after costs all but one below zero, against a luck bar of 1.38" width="720"></picture></a>

136 next-day rules on the point-in-time top 200, 2014-2019: 17 signals known at the close (past return over 1
to 250 days, opening gap, volume and delivery % against their recent average, distance from the 52-week
high, day range, close location), each with both signs, the top 5 or 10 stocks, traded intraday or overnight
with ₹50,000. Each rule's daily return is measured against the equal-weight top-200 basket traded the same
way, after finding 4's costs; intraday pays a round trip every day, overnight only for picks that change.
The winner and the pass test were [written down and pushed](runs/preregistration.md) before any later data
was read; the two later windows were then read once.

- **Costs turn the search around.** 38 of 136 rules beat the basket before costs and 1 after. The best
  before costs (low-range stocks, top 10, intraday) went from an annual Sharpe of 2.03 to −2.51.
- **The survivor did not clear the luck bar.** 12-month winners, top 5, held overnight: annual Sharpe 0.20
  after costs, against a luck bar of 1.38 for 136 tries. Deflated Sharpe ratio 0.000.
- **It held up in 2020-2022, then faded.** Annual Sharpe 0.75 in 2020-2022 (745 days), −0.37 in 2023 –
  Nov 2025 (714 days). By the pre-registered test it held up once, failed once.
- **Lower slippage does not rescue them.** NSE publishes
  [impact costs](https://www.nseindia.com/static/products-services/indices-impact-cost) for its indices well
  below 0.05%. With 0% and 0.02% slippage a side, still 1 of 136 rules is positive and no intraday rule is;
  the best intraday rule's annual Sharpe is −0.10 and −0.78.
- **Costs ranked the rules the same way each time; the before-cost edge did not carry over.** Rank
  correlation of the 136 after-cost Sharpes with the pick zone's: 0.83 and 0.85. With the cost drag alone:
  0.82 and 0.88. With the pick zone's before-cost Sharpes: 0.20 and 0.16. Rules positive after costs: 6 of
  136 in 2020-2022, 1 of 136 in 2023-2025.
- **Caveats.** 2023-2025 had been looked at in earlier work for other questions; the 2020-2022 window had not
  been used for next-day rules. The volume signals use raw volume, so split and bonus days look like spikes
  (8 of the 136 rules, none in the top 10).

### 6. Check a paper record every day and a no-edge rule looks proven 37% of the time

<a href="docs/img/paper.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/paper.png"><img src="docs/img/paper.gif" alt="Share of no-edge paper records trusted over 756 trading days: 37% when checked daily, 28% monthly, 3% monthly with the 5% shared across 36 looks, 5% with one look at the end" width="720"></picture></a>

Years of results needed (minimum track record length) use the median skew (0.28) and kurtosis (7.7) of the
136 next-day rules' daily returns after costs, 2014-2019, and 246 trading days a year; for a rule picked
from 136 tries the bar is the 95% quantile bar of finding 3. Checking habits are tested on 400 simulated
paper records of 756 trading days (about 3 years) with fat tails (Student t, 5 degrees of freedom), with no
edge and with a real annual Sharpe of 1, 2 and 3. A record counts as trusted the first time a check shows
the plain Sharpe check at or above its threshold.

- **A good next-day rule still needs months to years.** One rule decided in advance: 2.7 years of results at
  an annual Sharpe of 1, 0.7 at 2. The best of 136 tries: 11.2 and 2.8 years.
- **Daily checking trusts no-edge rules 37% of the time.** 148 of 400 no-edge records reached 95% on some
  day, half of them by day 48. Checking monthly: 111 of 400.
- **Fix the length in advance, or share the 5% across the looks.** One look at the end trusted 19 of 400 no-edge
  records; monthly looks with the 5% split across 36 checks trusted 12.
- **The strict habit is slower but still finds real edges.** A real Sharpe of 2 was trusted in 302 of 400
  records by monthly shared looks (half by day 346), 387 by one look at day 756, 397 by daily checks.

### 7. What to use: `dsr gate`, the check before trusting the best of a search

<a href="docs/img/verdict.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/verdict.png"><img src="docs/img/verdict.gif" alt="dsr gate on 400 searches per case: no edge passed 19 and 14 of 400 against a 5% target of 20; a real Sharpe-2 edge confirmed in 300 and 209 of 400" width="720"></picture></a>

```bash
uv run dsr gate returns.csv            # first column dates, then one column of daily returns after costs per variant
```

It passes the chosen rule (by default the best) only if its daily Sharpe is above its own Sharpe standard
error × Φ⁻¹(0.95^(1/N)), with N every variant tried (findings 2-3). Beside the verdict it prints the deflated
Sharpe ratio against the level that really gives 5% (0.763), the Li–Ji count of tries, and how long to
paper-trade before looking once, or the stricter level for monthly looks (finding 6). Run on 400 fresh
searches per case (100 tries, fat tails, 756 trading days) and on the real search of finding 5:

- **No edge: passed 19 of 400 with independent tries and 14 of 400 with near-copies** (5% is 20).
- **A real Sharpe-2 idea among 10 ideas × 10 near-copies: confirmed in 300 of 400; one real Sharpe-2 rule
  among 100 independent: 209 of 400.**
- **The 136 next-day rules: FAIL** (12-month winners, overnight, Sharpe 0.20 vs a bar of 1.38).

| Situation | Do | Don't |
|---|---|---|
| Picked the best of many variants | `dsr gate` with every variant's daily returns after costs | Trust its plain Sharpe or t-stat (fooled 199 of 200, finding 1) |
| Using the deflated Sharpe ratio | Treat about 0.76 as the 95% level (independent variants) | Require 0.95 (fooled 0-1 in 400, misses most real edges, finding 2) |
| Variants are near-copies | Count all of them; take luck from the best one's standard error | Shrink the count by correlation, or use the variants' own spread (finding 3) |
| Next-day trading on Zerodha | Intraday, budgeting 0.21% a round trip (₹50,000 in 5); overnight only if picks rarely change | Overnight delivery with small orders (DP ₹15.34 a stock sold, finding 4) |
| A next-day rule from simple price and volume signals | Expect it to fail after costs (1 of 136 survived, then faded) | Trade it without the gate and a paper record (finding 5) |
| Paper trading before adding money | Set the review length in advance and look once, or check monthly at PSR ≥ 0.9986 | Add money the first day it looks 95% good (37% of no-edge records, finding 6) |

## Quick start

```bash
uv sync
uv run dsr report basics                # topics: basics, calibration, trials, costs, search, paper, verdict
uv run python scripts/build_site.py     # site/index.html from docs/data
uv run pytest
```

Findings 1-3 need no data. Later findings read a local NSE bhavcopy archive with `panel.parquet`
(`DSR_LAKE_DIR=/path/to/lake uv run dsr report costs`); it is not committed, and nothing after 26 Nov
2025 is read from it.

## Design

- `src/dsr/stats.py`: probabilistic and deflated Sharpe ratio, the luck bar (expected best of N), minimum
  track record length, annualising by calendar time.
- `src/dsr/synth.py`: strategy families with a known true Sharpe, correlation, fat tails, skew and
  autocorrelation.
- `src/dsr/calibrate.py`: repeated searches with a known answer; the 95% quantile bar.
- `src/dsr/costs.py`: Zerodha round-trip costs, delivery and intraday, dated.
- `src/dsr/data.py`, `nextday.py`: the lake reader (stops at 26 Nov 2025) and next-day returns of the
  point-in-time top 200.
- `src/dsr/gate.py`: `dsr gate` — the check, with its printout.
- `src/dsr/paper.py`: the plain Sharpe check along a growing record; when each checking habit trusts it.
- `src/dsr/rules.py`: 17 next-day signals, 136 variants, daily net excess return of each.
- `src/dsr/trials.py`: effective number of tries (eigenvalue participation, Li–Ji, clusters) and the
  standard error of a Sharpe ratio.
- `src/dsr/reports.py`, `plots.py`, `site.py`: report numbers and charts, chart style, the lab page.
- Conventions: Sharpe ratios are daily inside the code and annualised by calendar time for display;
  kurtosis is the plain kind (normal = 3); the lab runs the same formulas and is checked against Python.
- Data: NSE daily bhavcopy archive, local only (from finding 4); rules are chosen on 2014-2019 and
  checked once on 2020-2022 and 2023 – Nov 2025 (`runs/check.json`, `dsr report check` refuses to rerun).
- Charts: every chart is a PNG plus an animated GIF made by `dsr report`.

Research only, not investment advice. MIT licence.
