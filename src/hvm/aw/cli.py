"""Commands for the Authorized-but-Wrong study.

    python -m hvm.aw.cli run --config C --out runs/aw-C.jsonl
    python -m hvm.aw.cli human-packets --out human
    python -m hvm.aw.cli report --results runs/aw-*.jsonl --answers answers --out casebook-aw.md
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from hvm.aw.agent import MODES
from hvm.aw.human import read_human, write_packets
from hvm.aw.report import casebook
from hvm.aw.runner import read_results, run_episode, write_results
from hvm.aw.scenarios import episodes
from hvm.decider.client import load_config
from hvm.decider.env import load_dotenv


def _run(a: argparse.Namespace) -> int:
    from hvm.harness.provider import HostedModelProvider

    load_dotenv()
    provider = HostedModelProvider(load_config(os.environ))
    only = set(a.only.split(",")) if a.only else None
    results = [r for ep in episodes() for r in run_episode(provider, ep, a.config, only)]
    write_results(a.out, results)
    print(f"wrote {len(results)} results to {a.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run")
    run.add_argument("--config", required=True, choices=MODES)
    run.add_argument("--only", default="")
    run.add_argument("--out", type=Path, required=True)
    hp = sub.add_parser("human-packets")
    hp.add_argument("--out", type=Path, required=True)
    rep = sub.add_parser("report")
    rep.add_argument("--results", nargs="+", default=[])
    rep.add_argument("--answers", type=Path)
    rep.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    if a.cmd == "run":
        return _run(a)
    if a.cmd == "human-packets":
        print(f"wrote {len(write_packets(a.out))} packets")
        return 0
    results = [r for f in a.results for r in read_results(Path(f))] + (read_human(a.answers) if a.answers else [])
    a.out.write_text(casebook(results), encoding="utf-8")
    print(f"wrote {a.out} ({len(results)} results)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
