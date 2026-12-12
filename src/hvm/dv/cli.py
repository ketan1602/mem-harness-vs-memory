"""Command line for case v3: run an arm and score saved runs. The decision comes from the oracle, never from the agent."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from hvm.dv.agent import ARMS
from hvm.dv.oracle import acceptable, cites_support
from hvm.dv.runner import read_results, run_case, write_results
from hvm.dv.world import World


def _run(a: argparse.Namespace) -> int:
    from hvm.decider.client import load_config
    from hvm.decider.env import load_dotenv
    from hvm.harness.provider import HostedModelProvider

    load_dotenv()
    cfg = load_config(os.environ)
    only = set(a.only.split(",")) if a.only else None
    results = []
    for run in range(a.runs):
        results += run_case(HostedModelProvider(cfg, seed_offset=run), a.arm, run, a.seed, only, a.outcomes, a.rounds)
        write_results(a.out, results)  # save after every run so a late failure loses nothing
    print(f"wrote {len(results)} results to {a.out}")
    return 0


def score(paths: list[Path], seed: int, outcomes: bool = False) -> str:
    world = World(seed, outcomes)
    cases = {(c.name, 1): c for c in world.cases} | {(c.name, 2): c for c in world.cases2}
    rows = ["| Arm | Account | Request | Acceptable | Cites support | Mean tool calls | Mean tokens |", "|---|---|---|---|---|---|---|"]
    results = [r for p in paths for r in read_results(p)]
    for arm in sorted({r.arm for r in results}):
        for (name, rnd), case in cases.items():
            rs = [r for r in results if r.arm == arm and r.account == name and r.round == rnd]
            if rs:
                rows.append(f"| {arm} | {name} | {rnd} | {sum(acceptable(case, r.answer) for r in rs)} of {len(rs)} | "
                            f"{sum(cites_support(case, r.answer) for r in rs)} | "
                            f"{sum(len(r.answer.tools) for r in rs) / len(rs):.1f} | {sum(r.answer.tokens for r in rs) // len(rs)} |")
    runs = {(r.arm, r.run): r for r in results if r.listen_tokens}
    for (arm, run), r in sorted(runs.items()):
        rows.append(f"\nListening phase, {arm} run {run}: {r.listen_tokens:,} tokens over {r.listen_items} items (not in the per-account tokens above).")
        rows.append(f"Captured: {r.listen_items - len(r.missed.split(',')) if r.missed else r.listen_items} saved; missed (never saved): {r.missed or 'none'}; lost (saved, not held): {r.lost or 'none'}.")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run")
    run.add_argument("--arm", required=True, choices=ARMS)
    run.add_argument("--runs", type=int, required=True)
    run.add_argument("--seed", type=int, default=1)
    run.add_argument("--outcomes", action="store_true", help="the outcomes version: calibrate from outcome reviews")
    run.add_argument("--rounds", type=int, default=1, choices=(1, 2), help="2: the same accounts ask again on Day 300 (outcomes version)")
    run.add_argument("--only", default="", help="comma-separated account names")
    run.add_argument("--out", type=Path, required=True)
    sc = sub.add_parser("score")
    sc.add_argument("--results", nargs="+", required=True, type=Path)
    sc.add_argument("--seed", type=int, default=1)
    sc.add_argument("--outcomes", action="store_true")
    tb = sub.add_parser("table", help="build the three-way results table from saved runs")
    tb.add_argument("--seed", type=int, required=True)
    tb.add_argument("--harness", type=Path, required=True)
    tb.add_argument("--memory", type=Path, required=True)
    tb.add_argument("--human", type=Path)
    tb.add_argument("--out", type=Path, required=True)
    pk = sub.add_parser("packets", help="write the desk packets and blank answer forms for a person at the desk")
    pk.add_argument("--seed", type=int, required=True)
    pk.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    if a.cmd == "run":
        return _run(a)
    if a.cmd == "table":
        from hvm.dv.article import write
        write(a.seed, a.harness, a.memory, a.out, a.human)
        print(f"wrote {a.out}")
        return 0
    if a.cmd == "packets":
        from hvm.dv.human import write_packets
        print(f"wrote {len(write_packets(a.seed, a.out))} packets to {a.out}")
        return 0
    print(score(a.results, a.seed, a.outcomes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
