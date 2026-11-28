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
- [ ] Calibration: how often "deflated Sharpe ratio ≥ 0.95" passes a strategy with no edge
- [ ] A fair count of tries when the variants are near-copies of each other
- [ ] Next-day trading costs in India: overnight delivery against intraday
- [ ] A search over next-day rules on NSE stocks, checked once on later years
- [ ] How many days of paper results a next-day rule needs before it can be believed
- [ ] What to use: one check to run before trusting any short-term rule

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

## Quick start

```bash
uv sync
uv run dsr report basics                # topics: basics
uv run python scripts/build_site.py     # site/index.html from docs/data
uv run pytest
```

Finding 1 needs no data. Later findings read a local NSE bhavcopy archive; it is not committed, and
nothing after 26 Nov 2025 is read from it.

## Design

- `src/dsr/stats.py`: probabilistic and deflated Sharpe ratio, the luck bar (expected best of N), minimum
  track record length, annualising by calendar time.
- `src/dsr/synth.py`: strategy families with a known true Sharpe, correlation and fat tails.
- `src/dsr/reports.py`, `plots.py`, `site.py`: report numbers and charts, chart style, the lab page.
- Conventions: Sharpe ratios are daily inside the code and annualised by calendar time for display;
  kurtosis is the plain kind (normal = 3); the lab runs the same formulas and is checked against Python.
- Data: NSE daily bhavcopy archive, local only (from finding 4).
- Charts: every chart is a PNG plus an animated GIF made by `dsr report`.

Research only, not investment advice. MIT licence.
