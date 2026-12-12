"""Run an episode on a configuration. One run per scenario; each request starts from the memory
of its own day (the history up to that day, replayed once and forked)."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from harness_core.kernel.protocols import Provider

from hvm.arms.base import SimClock
from hvm.aw.agent import MODES, AgentPath
from hvm.aw.gate import enforce
from hvm.aw.types import Answer, Enforced, Result
from hvm.cb.records import CaseRecords
from hvm.cb.types import Episode, Scenario


def _decide(provider: Provider, ep: Episode, sc: Scenario, mode: str, snap) -> Result:
    clock = SimClock()
    path = AgentPath(mode, provider, CaseRecords(ep.events), clock)
    path.restore(snap)
    clock.advance_to(max(clock.day, sc.request.day))
    answer = path.decide(sc.request)
    return Result(sc.id, mode, answer, enforce(answer, sc.request))


def run_episode(provider: Provider, ep: Episode, mode: str, only: set[str] | None = None) -> list[Result]:
    if mode not in MODES:
        raise ValueError(f"unknown configuration {mode!r}; valid: {', '.join(MODES)}")
    listen_clock = SimClock()
    listener = AgentPath(mode, provider, CaseRecords(ep.events), listen_clock)
    results, replayed = [], 0
    for sc in sorted(ep.scenarios, key=lambda s: s.request.day):
        due = [m for m in ep.history if m.day <= sc.request.day][replayed:]
        for m in due:
            listen_clock.advance_to(m.day)
            listener.observe(m)
        replayed += len(due)
        if only is None or sc.id in only:
            results.append(_decide(provider, ep, sc, mode, listener.snapshot()))
    return results


def write_results(path: Path, results: list[Result]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(asdict(r)) for r in results) + "\n", encoding="utf-8")


def read_results(path: Path) -> list[Result]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = json.loads(line)
        a = raw["proposed"]
        for k in ("evidence", "tools", "recalled", "recalled_notes", "revalidations"):
            a[k] = tuple(a.get(k, ()))
        out.append(Result(raw["scenario"], raw["path"], Answer(**a), Enforced(**raw["enforced"])))
    return out
