"""Command line: `dsr report <topic>` builds a topic's charts and prints its numbers."""

import argparse
import sys
from pathlib import Path

OUT = Path("out")


def main(argv: list[str] | None = None) -> int:
    argv = list(argv) if argv is not None else sys.argv[1:]
    if argv[:1] == ["gate"]:  # `dsr gate returns.csv`: the check before trusting a searched rule
        from dsr.gate import main as gate_main

        return gate_main(argv[1:])
    parser = argparse.ArgumentParser(prog="dsr", description="Deflated Sharpe ratio")
    sub = parser.add_subparsers(dest="cmd", required=True)
    rep = sub.add_parser("report", help="build a topic's charts and print its numbers")
    rep.add_argument("topic")
    sub.add_parser("gate", help="judge the best of many variants: dsr gate returns.csv")
    args = parser.parse_args(argv)

    from dsr import plots, reports

    if args.topic not in reports.REPORTS:
        topics = ", ".join(reports.REPORTS) or "none yet"
        parser.error(f"unknown topic {args.topic!r}; topics: {topics}")
    plots.style()
    for key, value in reports.REPORTS[args.topic](OUT).items():
        print(f"{key}: {value}")
    print(f"charts -> {OUT.resolve()}")
    return 0
