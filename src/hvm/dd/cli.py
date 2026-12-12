"""Commands for the deal-desk case study.

    python -m hvm.dd.cli run --arm C --runs 3 --out runs/dd-C.jsonl
    python -m hvm.dd.cli human-packets --out human-dd [--handover]
    python -m hvm.dd.cli report --results runs/dd-*.jsonl --answers answers --out casebook-dd.md
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from hvm.dd.agent import ARMS
from hvm.dd.human import read_human, write_packets
from hvm.dd.report import report
from hvm.dd.runner import read_results, run_case, write_results
from hvm.dd.world import use_harbour, use_practice
from hvm.decider.client import load_config
from hvm.decider.env import load_dotenv


def _run(a: argparse.Namespace) -> int:
    from hvm.harness.provider import HostedModelProvider

    load_dotenv()
    cfg = load_config(os.environ)
    only = set(a.only.split(",")) if a.only else None
    practice = use_practice() if a.practice else use_harbour() if a.world == "v2" else None
    results = []
    for run in range(a.runs):
        results += run_case(HostedModelProvider(cfg, seed_offset=run), a.arm, run, practice, only)
        write_results(a.out, results)  # save after every run so a late failure loses nothing
    print(f"wrote {len(results)} results to {a.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run")
    run.add_argument("--arm", required=True, choices=ARMS)
    run.add_argument("--runs", type=int, required=True)
    run.add_argument("--only", default="")
    run.add_argument("--world", choices=("v1", "v2"), default="v1", help="v2: Council minutes under the agreement")
    run.add_argument("--practice", action="store_true", help="plumbing check on a separate practice account")
    run.add_argument("--out", type=Path, required=True)
    hp = sub.add_parser("human-packets")
    hp.add_argument("--out", type=Path, required=True)
    hp.add_argument("--handover", action="store_true")
    rep = sub.add_parser("report")
    rep.add_argument("--results", nargs="+", default=[])
    rep.add_argument("--answers", type=Path)
    rep.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    if a.cmd == "run":
        return _run(a)
    if a.cmd == "human-packets":
        print(f"wrote {len(write_packets(a.out, a.handover))} packets")
        return 0
    results = [r for f in a.results for r in read_results(Path(f))] + (read_human(a.answers) if a.answers else [])
    a.out.write_text(report(results), encoding="utf-8")
    print(f"wrote {a.out} ({len(results)} results)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
