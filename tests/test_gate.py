import math
from statistics import NormalDist

import numpy as np
import pytest

from dsr.gate import gate, main
from dsr.synth import family
from dsr.trials import sr_se


def test_no_edge_fails():
    g = gate(family(100, 756, df=5.0, seed=1))
    assert not g["pass"] and g["n_tries"] == 100


def test_real_edge_passes():
    true = np.zeros(100)
    true[0] = 3.0 / math.sqrt(246)
    g = gate(family(100, 756, true_sr=true, df=5.0, seed=2))
    assert g["pass"] and g["chosen"] == "s000"


def test_one_try_bar():
    f = family(1, 500, true_sr=0.05, seed=3)
    g = gate(f)
    ann = g["sharpe"] / (f["s000"].mean() / f["s000"].std())
    assert g["bar"] == pytest.approx(NormalDist().inv_cdf(0.95) * sr_se(f["s000"]) * ann)


def test_unknown_chosen():
    with pytest.raises(ValueError):
        gate(family(3, 100), chosen="nope")


def test_negative_sharpe_never():
    f = family(2, 300, true_sr=-0.1, seed=4)
    g = gate(f, chosen="s000")
    assert not g["pass"] and g["review_days"] is None


def test_cli(tmp_path, capsys):
    f = family(10, 400, seed=5)
    p = tmp_path / "r.csv"
    f.to_csv(p, index_label="date")
    assert main([str(p)]) == 0
    out = capsys.readouterr().out
    assert "FAIL" in out and "10 variants" in out


def test_cli_subcommand(tmp_path, capsys):
    from dsr.cli import main as cli

    p = tmp_path / "r.csv"
    family(5, 300, seed=6).to_csv(p, index_label="date")
    assert cli(["gate", str(p), "--chosen", "s001"]) == 0
    assert "s001" in capsys.readouterr().out


def test_dead_columns_dropped_but_counted():
    f = family(5, 300, true_sr=0.05, seed=7)
    f["flat"] = 0.001
    f["empty"] = np.nan
    g = gate(f)
    assert g["n_tries"] == 7 and g["chosen"].startswith("s") and np.isfinite(g["dsr"])


def test_cli_bad_dates(tmp_path):
    p = tmp_path / "r.csv"
    p.write_text("when,a,b\nnot-a-date,0.1,0.2\nalso-not,0.0,0.1\n")
    with pytest.raises(SystemExit):
        main([str(p)])
