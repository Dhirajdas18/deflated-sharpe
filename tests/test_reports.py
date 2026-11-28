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
