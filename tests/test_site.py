import json
import re
from pathlib import Path

from dsr.site import build_html


def _data():
    d = json.loads(Path("docs/data/basics.json").read_text())
    d["cal"] = json.loads(Path("docs/data/calibration.json").read_text())
    d["trials"] = json.loads(Path("docs/data/trials.json").read_text())
    d["costs"] = json.loads(Path("docs/data/costs.json").read_text())
    d["search"] = json.loads(Path("docs/data/search.json").read_text())
    d["paper"] = json.loads(Path("docs/data/paper.json").read_text())
    return d


def test_site_builds():
    d = _data()
    html = build_html(d)
    assert "Sharpe lab" in html and "dsrCalc" in html
    assert "How often each check is fooled" in html and "$cal" not in html and "$reps" not in html
    assert "Counting near-copies" in html and "$trials" not in html
    assert "What a next-day trade costs" in html and "$costs" not in html
    assert "136 next-day rules" in html and "$search" not in html and "$bar" not in html
    assert "Paper trading: when to believe it" in html and "$paper" not in html
    assert not re.search(r"\$[a-z_]+\b", html.split("<script")[0])  # every placeholder filled
    assert "quant-lab" not in html.lower()
    for div in ("c-fooled", "c-copies", "c-costs", "c-search", "c-paper"):
        assert f'id="{div}" class="sim-chart' in html


def test_lab_formulas_match_python_in_node(tmp_path):
    import shutil
    import subprocess

    import pytest

    if not shutil.which("node"):
        pytest.skip("node not installed")
    d = json.loads(Path("docs/data/basics.json").read_text())
    js = re.search(r'<script id="dsr-math">(.*?)</script>', build_html(_data()), re.S).group(1)
    f = tmp_path / "check.js"
    f.write_text("globalThis.window = globalThis;\n" + js
                 + f"\nconsole.log(JSON.stringify({json.dumps(d['cases'])}.map(dsrCalc)));")
    got = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True,
                                    check=True).stdout)
    for c, g in zip(d["cases"], got, strict=True):
        for k in ("psr", "bar", "dsr"):
            assert abs(g[k] - c[k]) < 1e-6
        assert (g["trl_years"] is None) == (c["trl_years"] is None)
        if c["trl_years"] is not None:
            assert abs(g["trl_years"] - c["trl_years"]) < 1e-6 * max(1, c["trl_years"])


def test_charts_draw_in_node(tmp_path):
    """charts.js runs on the saved numbers: five charts, every plotted value finite."""
    import shutil
    import subprocess

    import pytest

    if not shutil.which("node"):
        pytest.skip("node not installed")
    html = build_html(_data())
    data = re.search(r'<script id="dsr-charts" type="application/json">(.*?)</script>', html,
                     re.S).group(1)
    f = tmp_path / "charts.js"
    f.write_text(
        "const calls = {};\n"
        "globalThis.document = { getElementById: () => ({ clientHeight: 380,"
        " textContent: " + json.dumps(data) + " }),"
        " documentElement: {} };\n"
        "globalThis.getComputedStyle = () => ({ getPropertyValue: () => '#000' });\n"
        "globalThis.matchMedia = () => ({ addEventListener() {} });\n"
        "globalThis.Plotly = { react: (id, traces) => { calls[id] = traces; } };\n"
        + (Path("src/dsr/charts.js").read_text())
        + "\nconsole.log(JSON.stringify(calls));")
    calls = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True,
                                      check=True).stdout)
    assert set(calls) == {"c-fooled", "c-copies", "c-costs", "c-search", "c-paper"}
    for traces in calls.values():
        for t in traces:
            vals = t["y"] if t.get("orientation") != "h" else t["x"]
            assert vals and all(isinstance(v, (int, float)) for v in vals)
