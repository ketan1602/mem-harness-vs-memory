"""Casebook commands: run an agent path, build the human worksheets, score, and write the report.

    python -m hvm.cb.cli run --path harness+memory --out runs/cb-harness-memory.jsonl
    python -m hvm.cb.cli human-history --out human
    python -m hvm.cb.cli human-requests --out human --casefiles casefiles
    python -m hvm.cb.cli report --results runs/*.jsonl --answers answers --out casebook.md
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from hvm.cb.human.ingest import read_human
from hvm.cb.human.packets import write_history_packets, write_request_packets
from hvm.cb.report import casebook
from hvm.cb.runner import PATHS, read_results, run_episode, write_results
from hvm.cb.scenarios import episodes
from hvm.decider.client import load_config
from hvm.decider.env import load_dotenv


def _run(a: argparse.Namespace) -> int:
    from hvm.harness.provider import HostedModelProvider

    load_dotenv()
    provider = HostedModelProvider(load_config(os.environ))
    wanted = set(a.episodes.split(","))
    results = [r for ep in episodes() if ep.id in wanted for r in run_episode(provider, ep, a.path)]
    write_results(a.out, results)
    print(f"wrote {len(results)} results to {a.out}")
    return 0


def _report(a: argparse.Namespace) -> int:
    results = [r for f in a.results for r in read_results(Path(f))]
    if a.answers:
        results += read_human(a.answers)
    a.out.write_text(casebook(results), encoding="utf-8")
    print(f"wrote {a.out} ({len(results)} results)")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run")
    run.add_argument("--path", required=True, choices=PATHS)
    run.add_argument("--episodes", default="E1,E2,E3")
    run.add_argument("--out", type=Path, required=True)
    hh = sub.add_parser("human-history")
    hh.add_argument("--out", type=Path, required=True)
    hr = sub.add_parser("human-requests")
    hr.add_argument("--out", type=Path, required=True)
    hr.add_argument("--casefiles", type=Path, required=True)
    rep = sub.add_parser("report")
    rep.add_argument("--results", nargs="+", default=[])
    rep.add_argument("--answers", type=Path)
    rep.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    if a.cmd == "run":
        return _run(a)
    if a.cmd == "human-history":
        print(f"wrote {len(write_history_packets(a.out))} history packets")
        return 0
    if a.cmd == "human-requests":
        print(f"wrote {len(write_request_packets(a.out, a.casefiles))} request packets")
        return 0
    return _report(a)


if __name__ == "__main__":
    raise SystemExit(main())
