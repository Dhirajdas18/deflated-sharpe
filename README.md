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

### 2. "Deflated Sharpe ≥ 0.95" lets through 0–1 lucky winners in 400, not 20: about 0.77 is the real 95% check

<a href="docs/img/calibration.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/calibration.png"><img src="docs/img/calibration.gif" alt="Share of no-edge searches whose best strategy passes, by kind of search: the deflated check at 0.95 almost never, the 95% quantile bar near 5% unless the tries are correlated" width="720"></picture></a>

For each kind of search, 400 fresh families of no-edge strategies (756 trading days unless named; 100
tries for the harder cases): fat tails, negative skew, autocorrelated returns, 1 or 10 years of results, and
tries correlated with each other. In each family the best strategy is picked and checked. A fair 95% check
passes it in about 20 of 400 (chance alone gives roughly 11 to 29). Beside the deflated check is a second
bar: the Sharpe the best of N independent no-edge tries stays below 95% of the time,
spread × Φ⁻¹(0.95^(1/N)). Power: one real strategy among 100, the rest no edge, fat tails, 2.9 years.

- **The 0.95 check is far stricter than it says.** With independent tries the best no-edge strategy
  passed in 0 or 1 of 400 families in every case, against the 20 a 95% check allows.
- **A deflated Sharpe of about 0.77 is the real 95% level.** The value that lets 20 of 400 through ran from
  0.724 to 0.795 across tries, tails, skew, autocorrelation and track length (median 0.773).
- **The quantile bar gets close to 5% without simulating.** It was fooled 9 to 28 times in 400 in those
  same cases.
- **Being too strict hides real edges.** A real annual Sharpe of 2 was picked as the best in 314 of 400
  families; the 0.95 check confirmed 72, the 0.773 level 208 and the quantile bar 204. At a real Sharpe of
  1 it was picked in 98 and confirmed in 3, 21 and 20: three years is too short to find it among 100 tries.
- **Correlated tries break both checks.** With tries correlated 0.5 and 0.9 the quantile bar was fooled 100
  and 150 times in 400, the deflated check 8 and 10. Both read the luck bar from the spread of the tries'
  Sharpes and count every try as a separate one; counting correlated tries is the next finding.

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

## Quick start

```bash
uv sync
uv run dsr report basics                # topics: basics, calibration, trials
uv run python scripts/build_site.py     # site/index.html from docs/data
uv run pytest
```

Finding 1 needs no data. Later findings read a local NSE bhavcopy archive; it is not committed, and
nothing after 26 Nov 2025 is read from it.

## Design

- `src/dsr/stats.py`: probabilistic and deflated Sharpe ratio, the luck bar (expected best of N), minimum
  track record length, annualising by calendar time.
- `src/dsr/synth.py`: strategy families with a known true Sharpe, correlation, fat tails, skew and
  autocorrelation.
- `src/dsr/calibrate.py`: repeated searches with a known answer; the 95% quantile bar.
- `src/dsr/trials.py`: effective number of tries (eigenvalue participation, Li–Ji, clusters) and the
  standard error of a Sharpe ratio.
- `src/dsr/reports.py`, `plots.py`, `site.py`: report numbers and charts, chart style, the lab page.
- Conventions: Sharpe ratios are daily inside the code and annualised by calendar time for display;
  kurtosis is the plain kind (normal = 3); the lab runs the same formulas and is checked against Python.
- Data: NSE daily bhavcopy archive, local only (later findings).
- Charts: every chart is a PNG plus an animated GIF made by `dsr report`.

Research only, not investment advice. MIT licence.
