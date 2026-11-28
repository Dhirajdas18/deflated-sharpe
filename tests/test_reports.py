import json

import dsr.reports as r


def test_report_basics_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "DATA", tmp_path)
    out = r.report_basics(tmp_path, n_strategies=20, n_days=300, families=10)
    assert 0 <= out["best: deflated Sharpe ratio"] <= 1
    d = json.loads((tmp_path / "basics.json").read_text())
    assert len(d["cases"]) == 20
    assert (tmp_path / "basics.png").exists()
