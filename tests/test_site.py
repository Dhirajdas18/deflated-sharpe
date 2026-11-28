import json
import re
from pathlib import Path

from dsr.site import build_html


def test_site_builds():
    d = json.loads(Path("docs/data/basics.json").read_text())
    d["cal"] = json.loads(Path("docs/data/calibration.json").read_text())
    d["trials"] = json.loads(Path("docs/data/trials.json").read_text())
    d["costs"] = json.loads(Path("docs/data/costs.json").read_text())
    d["search"] = json.loads(Path("docs/data/search.json").read_text())
    d["paper"] = json.loads(Path("docs/data/paper.json").read_text())
    html = build_html(d)
    assert "Sharpe lab" in html and "dsrCalc" in html
    assert "How often each check is fooled" in html and "$cal" not in html and "$reps" not in html
    assert "Counting near-copies" in html and "$trials" not in html
    assert "What a next-day trade costs" in html and "$costs" not in html
    assert "136 next-day rules" in html and "$search" not in html and "$bar" not in html
    assert "Paper trading: when to believe it" in html and "$paper" not in html
    assert not re.search(r"\$[a-z_]+\b", html.split("<script")[0])  # every placeholder filled
    assert "quant-lab" not in html.lower()
