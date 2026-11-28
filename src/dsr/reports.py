"""`dsr report <topic>`: each topic's numbers and charts. Every README figure is printed here."""

import json
import math
from pathlib import Path
from statistics import NormalDist

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dsr import plots
from dsr.stats import (
    annualise,
    dsr,
    expected_max,
    min_trl,
    min_trl_moments,
    moments,
    psr,
    psr_moments,
)
from dsr.synth import family

DATA = Path("docs/data")
Z95 = NormalDist().inv_cdf(0.95)
LAB_DAYS = 250  # trading days per year the lab assumes; editable there


def _lab_cases(k: int = 20, seed: int = 11) -> list[dict]:
    """Seeded inputs and the Python answers the lab must reproduce."""
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(k):
        u = rng.uniform
        c = {"sharpe": round(float(u(-0.5, 3)), 2), "years": round(float(u(0.5, 10)), 1),
             "skew": round(float(u(-1, 0.5)), 2), "kurt": round(float(u(3, 12)), 1),
             "trials": int(rng.choice([1, 2, 10, 50, 100, 1000])),
             "sd": round(float(u(0.1, 1)), 2), "days": LAB_DAYS}
        k_ = math.sqrt(c["days"])
        sr, n = c["sharpe"] / k_, round(c["years"] * c["days"])
        bar = expected_max(c["trials"], c["sd"] / k_)
        trl = min_trl_moments(sr, c["skew"], c["kurt"], bar)
        c |= {"psr": psr_moments(sr, n, c["skew"], c["kurt"]), "bar": bar * k_,
              "dsr": psr_moments(sr, n, c["skew"], c["kurt"], bar),
              "trl_years": None if math.isinf(trl) else trl / c["days"]}
        rows.append(c)
    return rows


def basics_chart(srs: np.ndarray, best: int, plain: float, deflated: float, out_dir: Path) -> None:
    """The 100 annual Sharpes with the plain and the deflated pass lines."""
    fig, ax = plt.subplots(figsize=(12, 4.2))
    y = np.random.default_rng(0).uniform(-1, 1, len(srs))
    ax.scatter(srs, y, s=36, color=plots.MUTED, zorder=2)
    ax.scatter(srs[best], y[best], s=64, color=plots.SERIES[1], zorder=3)
    plots.label_line_end(ax, srs[best], y[best], f"best of {len(srs)}: {srs[best]:.2f}",
                         plots.SERIES[1])
    for x, text, color in ((plain, "plain pass line", plots.SERIES[0]),
                           (deflated, "deflated pass line", plots.SERIES[2])):
        ax.axvline(x, color=color, lw=2)
        ax.annotate(text, (x, 1.25), xytext=(4, 0), textcoords="offset points", fontsize=9,
                    color=plots.TEXT, va="center")
    ax.axvline(0, color=plots.TEXT, lw=1)
    ax.set_ylim(-1.4, 1.4)
    ax.set_yticks([])
    ax.set_xlabel("Annual Sharpe ratio over 756 trading days (every strategy's true Sharpe is 0)")
    ax.set_title(f"{len(srs)} strategies with no edge: the best one passes the plain check",
                 loc="left")
    ax.grid(axis="y", visible=False)
    plots.save(fig, out_dir, "basics")


def report_basics(out_dir: Path, n_strategies: int = 100, n_days: int = 756, families: int = 200,
                  df: float = 5.0) -> dict:
    """Best of `n_strategies` lucky strategies (true Sharpe 0, t-distributed returns): the plain
    probabilistic Sharpe ratio against the deflated one, then how often each passes at 95% over
    `families` fresh families."""
    f = family(n_strategies, n_days, df=df, seed=0)
    srs = (f.mean() / f.std()).to_numpy()
    best = int(np.argmax(srs))
    r = f.iloc[:, best]
    sr, n, g3, g4 = moments(r)
    ann = annualise(1.0, f.index)  # daily → annual factor
    bar = expected_max(n_strategies, float(srs.std(ddof=1)))
    se = math.sqrt((1 - g3 * sr + (g4 - 1) / 4 * sr**2) / (n - 1))
    years = (f.index[-1] - f.index[0]).days / 365.25
    trl = min_trl(r, bar)
    passes = {"plain": 0, "deflated": 0}
    for s in range(1, families + 1):
        g = family(n_strategies, n_days, df=df, seed=s)
        gs = (g.mean() / g.std()).to_numpy()
        b = g.iloc[:, int(np.argmax(gs))]
        passes["plain"] += psr(b) >= 0.95
        passes["deflated"] += dsr(b, gs) >= 0.95
    out = {
        "strategies, years, true Sharpe": f"{n_strategies}, {years:.1f}, 0",
        "best: annual Sharpe": round(sr * ann, 2),
        "best: probabilistic Sharpe ratio vs 0": round(psr(r), 3),
        "luck bar (annual Sharpe the best of these reaches by luck)": round(bar * ann, 2),
        "best: deflated Sharpe ratio": round(dsr(r, srs), 3),
        "best: years of results needed to beat the luck bar":
            "never" if math.isinf(trl) else round(trl / n * years, 1),
        f"families where the best passes, of {families}: plain / deflated":
            f"{passes['plain']} / {passes['deflated']}",
    }
    basics_chart(srs * ann, best, Z95 * se * ann, (bar + Z95 * se) * ann, out_dir)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "basics.json").write_text(json.dumps({"numbers": out, "cases": _lab_cases()},
                                                 indent=1))
    return out


CAL_TRIALS = (10, 100, 1000)  # N for the plain cases; the harder cases use the middle one


def _cal_cases() -> list[tuple[str, int, int, dict]]:
    lo, mid, hi = CAL_TRIALS
    return [(f"{lo} tries", lo, 756, {}), (f"{mid} tries", mid, 756, {}),
            (f"{hi} tries", hi, 756, {}),
            ("fat tails (t, 5 df)", mid, 756, {"df": 5.0}),
            ("negative skew", mid, 756, {"skew": True}),
            ("autocorrelation +0.1", mid, 756, {"ar": 0.1}),
            ("autocorrelation −0.1", mid, 756, {"ar": -0.1}),
            ("1 year of results", mid, 250, {}), ("10 years of results", mid, 2520, {}),
            ("tries correlated 0.5", mid, 756, {"rho": 0.5}),
            ("tries correlated 0.9", mid, 756, {"rho": 0.9})]


def _calibrated_level(rows: list[dict]) -> float:
    """Median 5% DSR level over the cases with independent tries (correlated: finding 3)."""
    return float(np.median([r["threshold"] for r in rows if "correlated" not in r["case"]]))


def _rank_corr(a: dict, b: dict) -> float:
    """Spearman correlation of two {name: value} maps over their shared names."""
    k = list(a)
    return float(pd.Series([a[n] for n in k]).rank().corr(pd.Series([b[n] for n in k]).rank()))


def calibration_chart(rows: list[dict], out_dir: Path) -> None:
    """False-pass rate by case: DSR ≥ 0.95 against the quantile bar, with the 5% target."""
    fig, ax = plt.subplots(figsize=(12, 6))
    y = np.arange(len(rows))
    series = (("false_pass", "deflated check ≥ 0.95", plots.SERIES[0]),
              ("qbar_false_pass", "95% quantile bar", plots.SERIES[1]))
    for k, (key, name, color) in enumerate(series):
        ax.barh(y + (k - 0.5) * 0.38, [100 * r[key] for r in rows], height=0.34, color=color,
                label=name)
    ax.axvline(5, color=plots.TEXT, lw=1, ls="--")
    ax.annotate("5% target", (5, -0.9), xytext=(4, 0), textcoords="offset points", fontsize=9,
                color=plots.TEXT, va="center")
    ax.set_yticks(y, [r["case"] for r in rows])
    ax.invert_yaxis()
    ax.set_xlabel("Families where the best no-edge strategy passes (%)")
    ax.set_title("How often each check is fooled by the best of many no-edge strategies",
                 loc="left")
    ax.legend(loc="center right", frameon=False)
    ax.grid(axis="y", visible=False)
    plots.save(fig, out_dir, "calibration")


def report_calibration(out_dir: Path, reps: int = 400) -> dict:
    """False passes of the deflated check on families with no edge, the DSR threshold that really
    gives 5%, the 95% quantile bar as an alternative, and how often each catches one real edge."""
    from dsr.calibrate import simulate

    null, out = [], {}
    for i, (case, n, days, kw) in enumerate(_cal_cases()):
        a = simulate(n, days, reps, seed=100 + i, **kw)
        row = {"case": case, "tries": n, "days": days,
               "false_pass": float((a.dsr >= 0.95).mean()),
               "threshold": float(a.dsr.quantile(0.95)),
               "qbar_false_pass": float(a.qbar_pass.mean())}
        null.append(row)
        out[f"{case}: fooled of {reps} at DSR ≥ 0.95 / quantile bar, DSR giving 5%"] = (
            f"{(a.dsr >= 0.95).sum()} / {a.qbar_pass.sum()}, {row['threshold']:.3f}")
    thr = _calibrated_level(null)
    out["median DSR threshold giving 5%, independent tries"] = round(thr, 3)
    power, mid = [], CAL_TRIALS[1]
    idx = family(1, 756).index
    for j, annual in enumerate((1.0, 2.0)):
        a = simulate(mid, 756, reps, edge=annual / annualise(1.0, idx), seed=900 + j, df=5.0)
        p = {"annual": annual, "caught_095": float((a.picked_real & (a.dsr >= 0.95)).mean()),
             "caught_thr": float((a.picked_real & (a.dsr >= thr)).mean()),
             "caught_qbar": float((a.picked_real & a.qbar_pass).mean()),
             "picked": float(a.picked_real.mean())}
        power.append(p)
        out[f"one real edge, annual Sharpe {annual:g}, among {mid} (fat tails, 2.9 y): "
            f"of {reps}: picked / caught at 0.95 / at median threshold / quantile bar"] = (
            f"{a.picked_real.sum()} / {(a.picked_real & (a.dsr >= 0.95)).sum()} / "
            f"{(a.picked_real & (a.dsr >= thr)).sum()} / {(a.picked_real & a.qbar_pass).sum()}")
    calibration_chart(null, out_dir)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "calibration.json").write_text(json.dumps({"null": null, "power": power,
                                                       "threshold": thr, "reps": reps}, indent=1))
    return out


WAYS = {"raw_spread": "all tries, their spread", "raw": "all tries, standard error",
        "participation": "eigenvalue count", "liji": "Li–Ji count", "clusters": "cluster count"}


def _trial_cases(n: int) -> list[tuple[str, dict]]:
    g = n // 10
    return [("independent", {}), ("one idea, correlated 0.5", {"rho": 0.5}),
            ("one idea, correlated 0.9", {"rho": 0.9}),
            (f"10 ideas × {g} near-copies (0.9)", {"groups": 10, "rho_group": 0.9}),
            (f"20 ideas × {n // 20} variants (0.7)", {"groups": 20, "rho_group": 0.7}),
            (f"10 ideas × {g} near-copies, fat tails", {"groups": 10, "rho_group": 0.9, "df": 5.0})]


def trials_chart(rows: list[dict], out_dir: Path) -> None:
    """Fooled of `reps` per case and way of counting, with the 5% target."""
    fig, ax = plt.subplots(figsize=(12, 6.4))
    y = np.arange(len(rows))
    w = 0.16
    for k, (way, name) in enumerate(WAYS.items()):
        ax.barh(y + (k - 2) * w, [100 * r[f"pass_{way}"] for r in rows], height=w * 0.9,
                color=plots.SERIES[k], label=name)
    ax.axvline(5, color=plots.TEXT, lw=1, ls="--")
    ax.annotate("5% target", (5, -0.6), xytext=(4, 0), textcoords="offset points", fontsize=9,
                color=plots.TEXT, va="center")
    ax.set_yticks(y, [r["case"] for r in rows])
    ax.invert_yaxis()
    ax.set_xlabel("Searches where the best no-edge strategy passes the 95% quantile bar (%)")
    ax.set_title("Counting near-copies: which count of tries keeps a 95% check honest", loc="left")
    ax.legend(loc="lower right", frameon=False)
    ax.grid(axis="y", visible=False)
    plots.save(fig, out_dir, "trials")


def report_trials(out_dir: Path, reps: int = 400, n_trials: int = 100) -> dict:
    """The 95% quantile bar with five ways to count tries and set the spread, on searches with no
    edge and correlated variants; then power with one real strategy among near-copies."""
    from dsr.calibrate import COUNTS, simulate_counts

    null, out = [], {}
    for i, (case, kw) in enumerate(_trial_cases(n_trials)):
        a = simulate_counts(n_trials, 756, reps, seed=300 + i, **kw)
        row = {"case": case} | {f"pass_{w}": float(a[f"pass_{w}"].mean()) for w in COUNTS} | {
            f"n_{w}": float(a[f"n_{w}"].median()) for w in COUNTS}
        null.append(row)
        out[f"{case}: fooled of {reps} ({', '.join(WAYS[w] for w in COUNTS)})"] = " / ".join(
            str(int(a[f"pass_{w}"].sum())) for w in COUNTS)
        out[f"{case}: median count of tries"] = " / ".join(
            f"{row[f'n_{w}']:.0f}" for w in COUNTS)
    idx = family(1, 756).index
    power = []
    for j, annual in enumerate((1.0, 2.0)):
        # 10 ideas × near-copies; the first idea's copies all carry the edge
        a = simulate_counts(n_trials, 756, reps, edge=annual / annualise(1.0, idx), seed=950 + j,
                            edge_cols=n_trials // 10, groups=10, rho_group=0.9, df=5.0)
        p = {"annual": annual, "picked": float(a.picked_real.mean())} | {
            f"caught_{w}": float((a.picked_real & a[f"pass_{w}"]).mean()) for w in COUNTS}
        power.append(p)
        out[f"one real idea, annual Sharpe {annual:g}, among 10 ideas × {n_trials // 10} "
            f"near-copies (fat tails, 2.9 y), of {reps}: picked; confirmed per way"] = (
            f"{a.picked_real.sum()}; " + " / ".join(
                str(int((a.picked_real & a[f"pass_{w}"]).sum())) for w in COUNTS))
    trials_chart(null, out_dir)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "trials.json").write_text(json.dumps({"null": null, "power": power, "ways": WAYS,
                                                  "reps": reps}, indent=1))
    return out


COST_CASES = [("₹1,000", 1_000, 1), ("₹50,000", 50_000, 1), ("₹50,000", 50_000, 5),
              ("₹5 lakh", 500_000, 5), ("₹5 lakh", 500_000, 10)]
MAIN = ("₹50,000", 5)


def _next_day():
    from dsr.nextday import load, next_day_returns

    return next_day_returns(load())


def costs_chart(rows: list[dict], out_dir: Path) -> None:
    """Cost of one next-day round trip, by amount and style."""
    fig, ax = plt.subplots(figsize=(12, 4.8))
    labels = [f"{r['capital']} in {r['k']} stock{'s' if r['k'] > 1 else ''}"
              for r in rows if r["style"] == "intraday"]
    y = np.arange(len(labels))
    for k, (style, color) in enumerate((("delivery", plots.SERIES[0]),
                                        ("intraday", plots.SERIES[1]))):
        v = [100 * r["round_trip"] for r in rows if r["style"] == style]
        ax.barh(y + (k - 0.5) * 0.38, v, height=0.34, color=color,
                label="overnight (delivery)" if style == "delivery" else "intraday")
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Cost of one round trip, % of the amount traded "
                  "(Zerodha charges + 0.05% slippage a side)")
    ax.set_title("What each next-day trade costs: the edge a rule must beat every day", loc="left")
    ax.legend(loc="lower right", frameon=False)
    ax.grid(axis="y", visible=False)
    plots.save(fig, out_dir, "costs")


def report_costs(out_dir: Path) -> dict:
    """Round-trip costs of a next-day trade at each amount and style, as a yearly cost and as the
    annual Sharpe a rule needs before costs to break even and to pass the 95% luck bar."""
    from dsr.calibrate import quantile_bar
    from dsr.costs import RATES_DATE, round_trip
    from dsr.nextday import random_pick_excess

    rets = _next_day()
    days = rets.index.get_level_values("date").unique().sort_values()
    per_year = len(days) / ((days[-1] - days[0]).days / 365.25)
    col = {"delivery": "overnight", "intraday": "intraday"}
    sd = {}
    for st in ("delivery", "intraday"):
        for k in sorted({c[2] for c in COST_CASES}):
            sd[(st, k)] = float(random_pick_excess(rets, k, col[st], seed=7).std())
    bar = quantile_bar(100, 1.0) / math.sqrt(3)  # 95% bar for 100 tries over 3 years, annual Sharpe
    rows, out = [], {"rates": f"zerodha.com/charges, read {RATES_DATE}; slippage 0.05% a side",
                     "lake": f"top 200, {days[0].date()} to {days[-1].date()}, "
                             f"{per_year:.0f} trading days a year"}
    for st in ("delivery", "intraday"):
        for cap, amount, k in COST_CASES:
            rt = round_trip(amount / k, st)
            be = rt / sd[(st, k)] * math.sqrt(per_year)
            row = {"style": st, "capital": cap, "k": k, "round_trip": rt, "yearly": rt * per_year,
                   "sd": sd[(st, k)], "breakeven_sharpe": be, "needed_sharpe": be + bar,
                   "unaffordable": float((rets["price"] > amount / k).mean())}
            rows.append(row)
            out[f"{st}, {cap} in {k}: round trip, yearly cost, break-even / needed annual Sharpe, "
                "stock-days a share costs more than the amount"] = (
                f"{100 * rt:.3f}%, {100 * rt * per_year:.0f}%, {be:.2f} / {be + bar:.2f}, "
                f"{100 * row['unaffordable']:.1f}%")
    out["95% luck bar, 100 tries over 3 years (annual Sharpe)"] = round(bar, 2)
    for st in ("delivery", "intraday"):
        out[f"{st}, {MAIN[0]} in {MAIN[1]}, round trip at slippage 0 / 0.05% / 0.1%"] = " / ".join(
            f"{100 * round_trip(50_000 / MAIN[1], st, sl):.3f}%" for sl in (0, 0.0005, 0.001))
    costs_chart(rows, out_dir)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "costs.json").write_text(json.dumps({"rows": rows, "bar": bar, "per_year": per_year,
                                                 "rates_date": RATES_DATE}, indent=1))
    return out


CHECK = Path(__file__).resolve().parents[2] / "runs" / "check.json"
PICK = ("2014-01-06", "2019-12-31")
WINDOWS = {"2020-2022": ("2020-01-01", "2022-12-31"),
           "2023 - Nov 2025": ("2023-01-01", "2025-11-26")}


def _ann(r) -> float:
    r = r.dropna()
    return annualise(float(r.mean() / r.std()), r.index)


def search_summary(net, gross) -> dict:
    """Pick-zone winner, the dsr/03 gate (all tries, standard-error luck bar), DSR, Li–Ji count."""
    from dsr.calibrate import quantile_bar
    from dsr.trials import n_liji, sr_se

    net = net.dropna(how="all")
    srs = net.mean() / net.std()
    win = str(srs.idxmax())
    r = net[win].dropna()
    se = sr_se(r)
    bar = quantile_bar(net.shape[1], se)
    ann = annualise(1.0, r.index)
    g = gross.dropna(how="all")
    gs = g.mean() / g.std()
    return {"winner": win, "sharpe": float(srs[win] * ann), "bar": float(bar * ann),
            "gate_pass": bool(srs[win] > bar), "dsr": dsr(r, srs.to_numpy()),
            "n_tries": int(net.shape[1]), "n_liji": n_liji(net.corr().fillna(0).to_numpy()),
            "positive": int((net.mean() > 0).sum()), "mean_net": float(r.mean()),
            "top10": [[str(k), float(v * ann)] for k, v in srs.nlargest(10).items()],
            "gross_best": str(gs.idxmax()), "gross_best_sharpe": float(gs.max() * ann),
            "gross_best_net": float(srs[gs.idxmax()] * ann),
            "net_all": {str(k): float(v * ann) for k, v in srs.items()},
            "gross_all": {str(k): float(v * ann) for k, v in gs.items()}}


def run_checks() -> dict:
    """Once only: every variant's net excess return in each check window, into runs/check.json."""
    from dsr.rules import load, variant_returns, wide

    if CHECK.exists():
        raise FileExistsError(f"{CHECK} exists: the check windows are read once")
    res = {}
    for label, (a, b) in WINDOWS.items():
        net = variant_returns(wide(load(b)), a, b).dropna(how="all")
        res[label] = {"days": len(net), "first": str(net.index[0].date()),
                      "last": str(net.index[-1].date()),
                      "mean": {str(k): float(v) for k, v in net.mean().items()},
                      "sharpe": {str(k): _ann(net[k]) for k in net}}
    CHECK.parent.mkdir(exist_ok=True)
    CHECK.write_text(json.dumps(res, indent=1))
    return {k: f"{v['days']} days, {v['first']} to {v['last']}" for k, v in res.items()}


def search_chart(s: dict, out_dir: Path) -> None:
    """Every variant's pick-zone annual Sharpe before and after costs, sorted, with the luck bar."""
    fig, ax = plt.subplots(figsize=(12, 4.8))
    names = sorted(s["gross_all"], key=s["gross_all"].get)
    x = np.arange(len(names))
    ax.scatter(x, [s["gross_all"][n] for n in names], s=14, color=plots.MUTED, label="before costs")
    ax.scatter(x, [s["net_all"][n] for n in names], s=14, color=plots.SERIES[0],
               label="after costs")
    ax.axhline(s["bar"], color=plots.SERIES[1], lw=2)
    plots.label_line_end(ax, x[-1], s["bar"], "luck bar", plots.SERIES[1])
    ax.axhline(0, color=plots.TEXT, lw=1)
    ax.set_xticks([])
    ax.set_xlabel(f"{len(names)} next-day rules, sorted by Sharpe before costs")
    ax.set_ylabel("Annual Sharpe vs top-200 basket")
    before = sum(v > 0 for v in s["gross_all"].values())
    ax.set_title(f"2014-2019: {before} of {len(names)} rules beat the basket before costs, "
                 f"{s['positive']} after", loc="left")
    ax.legend(loc="upper left", frameon=False)
    ax.grid(axis="x", visible=False)
    plots.save(fig, out_dir, "search")


def report_search(out_dir: Path) -> dict:
    """Pick-zone search over 136 next-day rules, the gate, and (once run) the two checks."""
    from dsr.rules import load, variant_returns, wide

    w = wide(load(PICK[1]))
    net, gross = variant_returns(w, *PICK), variant_returns(w, *PICK, costs=False)
    s = search_summary(net, gross)
    for slip in (0.0, 0.0002):  # NSE's Nifty 50 impact cost is about 0.02% a side
        alt = variant_returns(w, *PICK, slippage=slip).dropna(how="all")
        sr = alt.mean() / alt.std()
        intra = [c for c in alt if c.endswith("intraday")]
        s[f"slippage_{slip}"] = {"positive": int((sr > 0).sum()),
                                 "intraday_positive": int((sr[intra] > 0).sum()),
                                 "best_intraday": float(sr[intra].max()
                                                        * annualise(1.0, alt.index))}
    out = {"pick zone": f"{PICK[0]} to {PICK[1]}, {len(net.dropna(how='all'))} signal days, "
                        f"₹{50_000:,} a day",
           "variants positive before / after costs":
               f"{sum(v > 0 for v in s['gross_all'].values())} / {s['positive']} of {s['n_tries']}",
           "best before costs: annual Sharpe before / after costs":
               f"{s['gross_best']}: {s['gross_best_sharpe']:.2f} / {s['gross_best_net']:.2f}",
           "slippage 0% / 0.02% a side: positive of 136; intraday positive; best intraday Sharpe":
               " / ".join(f"{s[k]['positive']}; {s[k]['intraday_positive']}; "
                          f"{s[k]['best_intraday']:.2f}"
                          for k in ("slippage_0.0", "slippage_0.0002")),
           "winner after costs (annual Sharpe)": f"{s['winner']}: {s['sharpe']:.2f}",
           "luck bar for the winner (annual Sharpe), gate":
               f"{s['bar']:.2f}, {'pass' if s['gate_pass'] else 'fail'}",
           "winner: deflated Sharpe ratio; Li–Ji count of tries":
               f"{s['dsr']:.3f}; {s['n_liji']:.0f} of {s['n_tries']}",
           "pick-zone top 10 after costs": ", ".join(f"{n} {v:.2f}" for n, v in s["top10"])}
    if CHECK.exists():
        chk = json.loads(CHECK.read_text())
        s["checks"] = {}
        for label, c in chk.items():
            top = [n for n, _ in s["top10"]]
            names = list(s["net_all"])
            rho = _rank_corr(s["net_all"], c["sharpe"])
            rho_gross = _rank_corr(s["gross_all"], c["sharpe"])
            drag = {n: s["gross_all"][n] - s["net_all"][n] for n in names}
            rho_cost = _rank_corr({n: -v for n, v in drag.items()}, c["sharpe"])
            win = s["winner"]
            held = c["mean"][win] > 0
            s["checks"][label] = {"held": held, "sharpe": c["sharpe"][win], "rho": rho,
                                  "rho_gross": rho_gross, "rho_cost": rho_cost,
                                  "top10_sharpe": [c["sharpe"][n] for n in top],
                                  "top10_positive": sum(c["mean"][n] > 0 for n in top),
                                  "positive": sum(v > 0 for v in c["mean"].values())}
            out[f"check {label} ({c['days']} days): winner held up; its annual Sharpe"] = (
                f"{'yes' if held else 'no'}; {c['sharpe'][win]:.2f}")
            out[f"check {label}: rank correlation with the pick zone; top 10 still positive; "
                "all positive"] = (f"{rho:.2f}; {s['checks'][label]['top10_positive']} of 10; "
                                   f"{s['checks'][label]['positive']} of {len(names)}")
            out[f"check {label}: rank correlation of its after-cost Sharpes with the pick zone's "
                "before-cost Sharpes; with lower cost drag alone"] = (
                f"{rho_gross:.2f}; {rho_cost:.2f}")
    search_chart(s, out_dir)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "search.json").write_text(json.dumps(s, indent=1))
    return out


DAYS_A_YEAR = 246  # NSE trading days a year, 2014-2019 (dsr/04)
PAPER_DAYS = 756


def _rule_moments() -> tuple[float, float]:
    """Median skew and kurtosis of the 136 next-day rules' daily net returns, 2014-2019."""
    from dsr.rules import load, variant_returns, wide

    net = variant_returns(wide(load(PICK[1])), *PICK)
    m = [moments(net[c])[2:] for c in net]
    return float(np.median([x[0] for x in m])), float(np.median([x[1] for x in m]))


def _stop_rules() -> dict[str, tuple[np.ndarray, float]]:
    daily = np.arange(19, PAPER_DAYS)
    monthly = np.arange(20, PAPER_DAYS + 1, 21) - 1
    return {"every day, 95%": (daily, 0.95), "every month, 95%": (monthly, 0.95),
            f"every month, {len(monthly)} looks shared": (monthly, 1 - 0.05 / len(monthly)),
            "once, at the end": (np.array([PAPER_DAYS - 1]), 0.95)}


def paper_chart(trusted_by_day: dict, out_dir: Path) -> None:
    """Share of no-edge paper records trusted by each day, per checking habit."""
    fig, ax = plt.subplots(figsize=(12, 4.6))
    for k, (rule, y) in enumerate(trusted_by_day.items()):
        x = np.arange(1, len(y) + 1)
        if rule.startswith("once"):
            ax.scatter([x[-1]], [100 * y[-1]], s=64, color=plots.SERIES[k], zorder=3)
            # label lifted clear of the line just below it
            plots.label_line_end(ax, x[-1], 100 * y[-1] + 2.5, rule, plots.SERIES[k])
        else:
            ax.plot(x, 100 * y, color=plots.SERIES[k], lw=2)
            plots.label_line_end(ax, x[-1], 100 * y[-1], rule, plots.SERIES[k])
    ax.axhline(5, color=plots.TEXT, lw=1, ls="--")
    ax.set_xlabel("Trading days of paper results")
    ax.set_ylabel("No-edge rules trusted so far (%)")
    ax.set_title("Checking every day makes a no-edge rule look proven far more than 5% of the time",
                 loc="left")
    ax.set_xlim(0, PAPER_DAYS * 1.25)
    plots.save(fig, out_dir, "paper")


def report_paper(out_dir: Path, reps: int = 400) -> dict:
    """Years of results a next-day rule needs (minTRL), and how checking habits change how often a
    no-edge paper record gets trusted, on fat-tailed paths over 756 trading days."""
    from dsr.paper import first_trust, running_psr

    g3, g4 = _rule_moments()
    out = {"next-day rules' median skew, kurtosis (2014-2019)": f"{g3:.2f}, {g4:.1f}"}
    years = []
    for n_tries in (1, 136):
        alpha = 1 - 0.95 ** (1 / n_tries)
        for annual in (0.5, 1.0, 2.0, 3.0):
            n = min_trl_moments(annual / math.sqrt(DAYS_A_YEAR), g3, g4, 0.0, alpha)
            years.append({"tries": n_tries, "sharpe": annual, "years": n / DAYS_A_YEAR})
        out[f"years of results needed, {n_tries} tr{'y' if n_tries == 1 else 'ies'}, "
            "annual Sharpe 0.5 / 1 / 2 / 3"] = " / ".join(
            f"{y['years']:.1f}" for y in years[-4:])
    rules = _stop_rules()
    res, by_day = [], {}
    for j, annual in enumerate((0.0, 1.0, 2.0, 3.0)):
        f = family(reps, PAPER_DAYS, true_sr=annual / math.sqrt(DAYS_A_YEAR), df=5.0, seed=700 + j)
        p = running_psr(f.to_numpy())
        for rule, (looks, thr) in rules.items():
            t = first_trust(p, looks, thr)
            hit = t >= 0
            res.append({"sharpe": annual, "rule": rule, "trusted": float(hit.mean()),
                        "median_days": float(np.median(t[hit]) + 1) if hit.any() else None})
            if annual == 0:
                by_day[rule] = np.array([(hit & (t <= d)).mean() for d in range(PAPER_DAYS)])
        out[f"true annual Sharpe {annual:g}: trusted within {PAPER_DAYS} days of {reps} "
            "(median days to trust), per habit"] = "; ".join(
            f"{r['rule']}: {round(r['trusted'] * reps)}"
            + (f" ({r['median_days']:.0f})" if r["median_days"] else "")
            for r in res[-len(rules):])
    paper_chart(by_day, out_dir)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "paper.json").write_text(json.dumps({"years": years, "rules": res, "skew": g3,
                                                 "kurt": g4, "reps": reps}, indent=1))
    return out


def _search_returns():
    from dsr.rules import load, variant_returns, wide

    return variant_returns(wide(load(PICK[1])), *PICK).dropna(how="all")


def verdict_chart(res: dict, edge: dict, reps: int, out_dir: Path) -> None:
    """`dsr gate` passes of `reps` per known case: no-edge passes against the 5% target, and how
    often the real edge is the one confirmed."""
    fig, ax = plt.subplots(figsize=(12, 4.2))
    cases = list(edge)
    y = np.arange(len(cases))
    v = [res[c]["real"] if edge[c] else res[c]["pass"] for c in cases]
    ax.barh(y, v, height=0.55, color=[plots.SERIES[0] if edge[c] else plots.SERIES[1]
                                      for c in cases])
    for k, x in enumerate(v):
        # labels start clear of the 5% line
        ax.annotate(f"{x} of {reps}", (max(x, 0.05 * reps), k), xytext=(6, 0),
                    textcoords="offset points",
                    fontsize=10, color=plots.TEXT, va="center")
    ax.axvline(0.05 * reps, color=plots.TEXT, lw=1, ls="--")
    ax.annotate(f"5% target ({0.05 * reps:.0f} of {reps})", (0.05 * reps, -0.4),
                xytext=(4, 0), textcoords="offset points", fontsize=9, color=plots.TEXT,
                va="center")
    ax.set_yticks(y, [c + (": real one confirmed" if edge[c] else ": passed")
                      for c in cases])
    ax.invert_yaxis()
    ax.set_xlim(0, reps)
    ax.set_xlabel(f"Searches out of {reps} (100 tries, fat tails, 756 trading days)")
    ax.set_title("dsr gate: no-edge searches pass near 5%, real edges are mostly confirmed",
                 loc="left")
    ax.grid(axis="y", visible=False)
    plots.save(fig, out_dir, "verdict")


def report_verdict(out_dir: Path, reps: int = 400) -> dict:
    """`dsr gate` on cases with a known answer, then on the 136 next-day rules (2014-2019)."""
    from dsr.gate import gate

    daily = 1 / annualise(1.0, family(1, 756).index)  # the synthetic calendar gate() annualises by
    cases = {"no edge, 100 independent tries": ({}, 0.0, 1),
             "no edge, 10 ideas × 10 near-copies": ({"groups": 10, "rho_group": 0.9}, 0.0, 1),
             "real idea of Sharpe 2 (10 copies) among 10 ideas": (
                 {"groups": 10, "rho_group": 0.9}, 2.0, 10),
             "one real Sharpe-2 rule among 100 independent": ({}, 2.0, 1)}
    out, res = {}, {}
    for i, (case, (kw, annual, cols)) in enumerate(cases.items()):
        true = np.zeros(100)
        true[:cols] = annual * daily
        passed = real = 0
        for k in range(reps):
            g = gate(family(100, 756, true_sr=true, df=5.0, seed=500_000 + 1000 * i + k, **kw))
            passed += g["pass"]
            real += g["pass"] and int(g["chosen"][1:]) < cols and annual > 0
        res[case] = {"pass": passed, "real": real}
        out[f"dsr gate, {case}, fat tails, 756 days: passed of {reps}"
            + (" (the real one)" if annual else "")] = real if annual else passed
    verdict_chart(res, {c: a > 0 for c, (_, a, _) in cases.items()}, reps, out_dir)
    g = gate(_search_returns())
    res["search"] = {k: v for k, v in g.items() if k != "pass"} | {"pass": g["pass"]}
    out["dsr gate on the 136 next-day rules, 2014-2019"] = (
        f"{'PASS' if g['pass'] else 'FAIL'}: {g['chosen']}, Sharpe {g['sharpe']:.2f} vs bar "
        f"{g['bar']:.2f}; review length "
        + ("never" if g["review_days"] is None else f"{g['review_years']:.1f} years"))
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "verdict.json").write_text(json.dumps({"cases": res, "reps": reps}, indent=1))
    return out


REPORTS = {"basics": report_basics, "calibration": report_calibration, "trials": report_trials,
           "costs": report_costs, "search": report_search, "check": lambda _: run_checks(),
           "paper": report_paper, "verdict": report_verdict}
