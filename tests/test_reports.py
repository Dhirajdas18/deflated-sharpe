import json

import dsr.reports as r


def test_report_basics_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "DATA", tmp_path)
    out = r.report_basics(tmp_path, n_strategies=20, n_days=300, families=10)
    assert 0 <= out["best: deflated Sharpe ratio"] <= 1
    d = json.loads((tmp_path / "basics.json").read_text())
    assert len(d["cases"]) == 20
    assert (tmp_path / "basics.png").exists()


def test_report_calibration_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "DATA", tmp_path)
    monkeypatch.setattr(r, "CAL_TRIALS", (5, 20, 40))
    out = r.report_calibration(tmp_path, reps=20)
    d = json.loads((tmp_path / "calibration.json").read_text())
    assert {"case", "false_pass", "threshold", "qbar_false_pass"} <= set(d["null"][0])
    assert d["power"] and out
    assert (tmp_path / "calibration.png").exists()


def test_report_trials_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "DATA", tmp_path)
    out = r.report_trials(tmp_path, reps=10, n_trials=20)
    d = json.loads((tmp_path / "trials.json").read_text())
    assert d["null"] and d["power"] and out
    assert (tmp_path / "trials.png").exists()


def test_report_costs_runs(tmp_path, monkeypatch):
    import numpy as np
    import pandas as pd

    days = pd.bdate_range("2014-01-06", periods=300)
    idx = pd.MultiIndex.from_product([days, [f"S{i}" for i in range(20)]], names=["date", "symbol"])
    rng = np.random.default_rng(0)
    fake = pd.DataFrame({"overnight": rng.normal(0, 0.02, len(idx)),
                         "intraday": rng.normal(0, 0.015, len(idx)),
                         "price": rng.uniform(50, 5000, len(idx))}, index=idx)
    monkeypatch.setattr(r, "DATA", tmp_path)
    monkeypatch.setattr(r, "_next_day", lambda: fake)
    out = r.report_costs(tmp_path)
    d = json.loads((tmp_path / "costs.json").read_text())
    assert len(d["rows"]) == 10 and out
    assert (tmp_path / "costs.png").exists()


def test_search_summary_and_gate():
    import numpy as np
    import pandas as pd

    days = pd.bdate_range("2014-01-06", periods=500)
    rng = np.random.default_rng(1)
    net = pd.DataFrame(rng.normal(0, 0.01, (500, 6)), index=days, columns=list("abcdef"))
    net["a"] += 0.004  # one strong variant
    s = r.search_summary(net, net + 0.001)
    assert s["winner"] == "a" and s["gate_pass"]
    assert s["n_tries"] == 6 and 1 <= s["n_liji"] <= 6 + 1e-9
    assert len(s["top10"]) == 6


def test_run_checks_refuses_to_overwrite(tmp_path, monkeypatch):
    import pytest

    f = tmp_path / "check.json"
    f.write_text("{}")
    monkeypatch.setattr(r, "CHECK", f)
    with pytest.raises(FileExistsError):
        r.run_checks()


def test_report_paper_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "DATA", tmp_path)
    monkeypatch.setattr(r, "_rule_moments", lambda: (-0.3, 8.0))
    out = r.report_paper(tmp_path, reps=30)
    d = json.loads((tmp_path / "paper.json").read_text())
    assert {"years", "rules"} <= set(d) and out
    assert (tmp_path / "paper.png").exists()


def test_report_verdict_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "DATA", tmp_path)
    monkeypatch.setattr(r, "_search_returns", lambda: r.family(20, 300, seed=1))
    out = r.report_verdict(tmp_path, reps=10)
    assert any("136" in k or "search" in k for k in out)
    assert (tmp_path / "verdict.json").exists()


def test_lake_reports_stop_at_pick_end(monkeypatch):
    import dsr.rules as rules

    seen = []
    monkeypatch.setattr(rules, "load", lambda end, lake_dir=None: seen.append(end) or 1 / 0)
    for f in (r._search_returns, r._rule_moments):
        try:
            f()
        except ZeroDivisionError:
            pass
    assert seen == ["2019-12-31", "2019-12-31"]


def test_calibrated_level_skips_correlated_cases():
    rows = [{"case": "10 tries", "threshold": 0.7}, {"case": "fat tails", "threshold": 0.8},
            {"case": "x", "threshold": 0.76}, {"case": "tries correlated 0.9", "threshold": 0.95}]
    assert r._calibrated_level(rows) == 0.76


def test_rank_corr():
    a = {"x": 1.0, "y": 2.0, "z": 3.0}
    assert r._rank_corr(a, {"x": 10, "y": 20, "z": 30}) == 1.0
    assert r._rank_corr(a, {"x": 30, "y": 20, "z": 10}) == -1.0
