"""Build site/index.html from the committed derived data in docs/data."""

import json
from pathlib import Path

from dsr.site import build_html


def main() -> None:
    d = json.loads(Path("docs/data/basics.json").read_text())
    d["cal"] = json.loads(Path("docs/data/calibration.json").read_text())
    d["trials"] = json.loads(Path("docs/data/trials.json").read_text())
    d["costs"] = json.loads(Path("docs/data/costs.json").read_text())
    d["search"] = json.loads(Path("docs/data/search.json").read_text())
    d["paper"] = json.loads(Path("docs/data/paper.json").read_text())
    out = Path("site/index.html")
    out.parent.mkdir(exist_ok=True)
    out.write_text(build_html(d), encoding="utf-8")
    print(f"{out} ({out.stat().st_size / 1e3:.0f} kB)")


if __name__ == "__main__":
    main()
