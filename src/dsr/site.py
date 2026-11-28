"""The Sharpe lab: one static page; the calculator runs in the browser."""

import datetime
import json
import re
from pathlib import Path
from string import Template

from dsr import plots

FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'
ICON = (
    "data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22%3E"
    "%3Cpath d=%22M1 8h3l1-4 2 8 2-6 1 2h5%22 fill=%22none%22"
    " stroke=%22%232a78d6%22 stroke-width=%221.8%22 stroke-linejoin=%22round%22/%3E"
    "%3C/svg%3E"
)
HERE = Path(__file__).parent
CHARTS = (HERE / "charts.js").read_text(encoding="utf-8")
LAB = (HERE / "lab.html").read_text(encoding="utf-8")
PAGE = Template((HERE / "page.html").read_text(encoding="utf-8"))
REPO = "https://github.com/Dhirajdas18/deflated-sharpe"


def lab_section(d: dict) -> str:
    cal = d["cal"]
    lab = LAB.replace("$cal", json.dumps({k: cal[k] for k in ("null", "threshold")},
                                         separators=(",", ":")))
    t = d["trials"]
    lab = lab.replace("$trials", json.dumps({k: t[k] for k in ("null", "ways")},
                                            separators=(",", ":")))
    k = d["costs"]
    lab = lab.replace("$costs", json.dumps({"rows": k["rows"]}, separators=(",", ":")))
    lab = lab.replace("$ratesdate", k["rates_date"])
    sr = d["search"]
    lab = lab.replace("$search", json.dumps({k: sr[k] for k in ("top10", "checks")},
                                            separators=(",", ":")))
    lab = lab.replace("$bar", f"{sr['bar']:.2f}")
    lab = lab.replace("$paper", json.dumps({k: d["paper"][k] for k in ("years", "rules")},
                                           separators=(",", ":")))
    return lab.replace("$reps", f"{cal['reps']:,}") + charts_js(d)


def charts_js(d: dict) -> str:
    """The results charts (charts.js), drawn in the browser from the saved numbers."""
    sr = d["search"]
    data = {"cal": d["cal"]["null"], "trials": d["trials"]["null"], "ways": d["trials"]["ways"],
            "costs": d["costs"]["rows"], "paper": d["paper"]["years"],
            "search": {"top10": sr["top10"], "checks": sr["checks"], "bar": sr["bar"]}}
    return ('<script id="dsr-charts" type="application/json">' + json.dumps(data) + "</script>\n"
            "<script>\n" + CHARTS + "</script>")


def method_section(_: dict) -> str:
    return """<ul class="plain">
<li>Sharpe ratio: average daily return over its standard deviation. Above it is shown per year.</li>
<li>Plain check (probabilistic Sharpe ratio): the chance the true Sharpe is above 0, given how many
days of results there are and how skewed and fat-tailed the returns are.</li>
<li>Luck bar: the Sharpe the best of N variants with no edge reaches by chance, from the spread of
their Sharpes (Bailey and López de Prado).</li>
<li>Deflated check: the same chance, but against the luck bar instead of 0.</li>
<li>Years needed (minimum track record length): how long the results must run before the deflated
check passes at 95%, if the Sharpe ratio stays where it is.</li>
<li>What to use: <code>dsr gate returns.csv</code> passes the best of a search only if its Sharpe
beats its own standard error × Φ⁻¹(0.95^(1/N)), counting every variant tried, with returns taken
after costs. Paper-trade for a length set in advance and look once, or check monthly with the 5%
shared across the looks.</li>
<li>The calculator above uses the variants’ own spread, as the published formula does; with
near-copy variants that spread is too small (finding 3), so use <code>dsr gate</code> on the
returns instead.</li>
</ul>"""


SECTIONS = [
    ("Sharpe lab", "Enter a strategy's Sharpe ratio, how long it ran and how many variants were "
     "tried, and see whether it beats luck. Research only, not investment advice.", lab_section),
    ("Method and caveats", "What each number means.", method_section),
]


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def build_html(d: dict) -> str:
    parts, nav = [], []
    for title, blurb, make in SECTIONS:
        sid = _slug(title)
        nav.append(f'<li><a href="#{sid}">{title}</a></li>')
        parts.append(f'<section id="{sid}">\n<h2>{title}</h2>\n<p>{blurb}</p>\n{make(d)}\n'
                     "</section>")
    dk, s = plots.DARK, plots.SERIES
    return PAGE.substitute(
        updated=datetime.date.today().strftime("%d %b %Y").lstrip("0"),
        icon=ICON, font=FONT, repo=REPO,
        surface=plots.SURFACE, text=plots.TEXT, text2=plots.TEXT_2, grid=plots.GRID,
        accent=s[0], accent2=s[1], green=s[2], violet=s[6], muted=plots.MUTED,
        d_surface=dk[plots.SURFACE], d_text=dk[plots.TEXT], d_text2=dk[plots.TEXT_2],
        d_grid=dk[plots.GRID], d_accent=dk[s[0]], d_accent2=dk[s[1]], d_green=dk[s[2]],
        d_violet=dk[s[6]], d_muted="#6b6a64",
        nav="\n".join(nav), sections="\n".join(parts),
    )
