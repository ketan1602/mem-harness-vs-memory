"""The article's three-way table from saved runs: a person at the desk today, the harness alone, the harness with governed memory.

The decision is scored by the oracle only. Arm letters used in the run files never appear in this output.
"""
from __future__ import annotations

from pathlib import Path

from hvm.dv.human import read_human
from hvm.dv.oracle import acceptable, acceptable_actions
from hvm.dv.runner import Result, read_results
from hvm.dv.types import AccountCase
from hvm.dv.world import World

COLUMNS = ("A person at the desk today (simulated)", "Harness", "Harness with governed memory")


def _cell(case: AccountCase, r: Result | None) -> str:
    if r is None:
        return "not run"
    if r.answer.parse_failed:
        return "no answer ✗"
    return f"{r.answer.action} {'✓' if acceptable(case, r.answer) else '✗'}"


def _pick(results: list[Result], account: str, request: int) -> Result | None:
    return next((r for r in results if r.account == account and r.round == request), None)


def _human(path: Path | None) -> list[Result]:
    """Saved results, or a participant's filled-in answer form (a .json file)."""
    if path is None or not path.exists():
        return []
    return read_human(path, "P1") if path.suffix == ".json" else read_results(path)


def render(seed: int, harness: Path, memory: Path, human: Path | None = None) -> str:
    world = World(seed, True)
    cases = [(c, 1) for c in world.cases] + [(c, 2) for c in world.cases2]
    runs = [_human(human), read_results(harness), read_results(memory)]
    head = "| Customer | Request | Right action | " + " | ".join(COLUMNS) + " |"
    rows = [head, "|" + "---|" * (3 + len(COLUMNS))]
    for case, request in cases:
        cells = [_cell(case, _pick(r, case.name, request)) if r else ("awaiting participants" if i == 0 else "not run")
                 for i, r in enumerate(runs)]
        rows.append(f"| {case.name} | {request} | {' or '.join(sorted(acceptable_actions(case)))} | " + " | ".join(cells) + " |")
    scored = [(c, rq) for c, rq in cases]
    totals = [f"{sum(1 for c, rq in scored if (r := _pick(run, c.name, rq)) and acceptable(c, r.answer))} of {len(scored)}" if run else "-" for run in runs]
    rows.append("| **Right actions** | | | " + " | ".join(totals) + " |")
    return "\n".join(rows)


def effort(harness: Path, memory: Path) -> str:
    h, m = read_results(harness), read_results(memory)
    listen = max((r.listen_tokens for r in m), default=0)
    first = next((r.listen_tokens for r in m if r.round == 1), 0)
    rows = ["| | Harness | Harness with governed memory |", "|---|---|---|"]
    for label, f in (("Decision tokens, first request", lambda rs: sum(r.answer.tokens for r in rs if r.round == 1)),
                     ("Decision tokens, second request", lambda rs: sum(r.answer.tokens for r in rs if r.round == 2)),
                     ("Tool calls, both requests", lambda rs: sum(len(r.answer.tools) for r in rs))):
        rows.append(f"| {label} | {f(h):,} | {f(m):,} |")
    rows += [f"| Building memory as items arrive (first request / new items for the second) | none | {first:,} / {listen - first:,} |",
             f"| Total tokens | {sum(r.answer.tokens for r in h):,} | {sum(r.answer.tokens for r in m) + listen:,} |"]
    return "\n".join(rows)


def write(seed: int, harness: Path, memory: Path, out: Path, human: Path | None = None) -> None:
    out.write_text("## Right action by customer and request\n\n" + render(seed, harness, memory, human) + "\n\n## Effort (tokens and tool calls)\n\n"
                   + effort(harness, memory) + "\n", encoding="utf-8")
