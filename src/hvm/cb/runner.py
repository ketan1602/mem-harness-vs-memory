"""Run an episode on a path. One run per scenario; every request starts from the same memory."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from harness_core.kernel.protocols import Provider

from hvm.arms.base import SimClock
from hvm.cb.agent import AgentPath
from hvm.cb.memory import NotePlugin
from hvm.cb.records import CaseRecords
from hvm.cb.rulebook import PRINCIPLES
from hvm.cb.types import Answer, Episode, Scenario

PATHS = ("harness", "harness+memory")
TTL_DAYS = 90  # pre-registered freshness window for experience notes; seed notes never expire


@dataclass(frozen=True, slots=True)
class Result:
    scenario: str
    path: str
    answer: Answer

    def to_json(self) -> dict:
        return asdict(self)


def _seeded(clock: SimClock) -> NotePlugin:
    plugin = NotePlugin(clock, TTL_DAYS)
    for pid, text in PRINCIPLES.items():
        plugin.seed(f"Principle {pid}: {text}")
    return plugin


def _decide(provider: Provider, ep: Episode, sc: Scenario, notes) -> Answer:
    clock = SimClock()
    plugin = None
    if notes is not None:
        plugin = NotePlugin(clock, TTL_DAYS)
        plugin.load(notes)
    clock.advance_to(max(clock.day, sc.request.day))
    return AgentPath(provider, CaseRecords(ep.events), clock, plugin).decide(sc.request)


def run_episode(provider: Provider, ep: Episode, path: str) -> list[Result]:
    if path not in PATHS:
        raise ValueError(f"unknown path {path!r}; valid: {', '.join(PATHS)}")
    results: list[Result] = []
    listen_clock = SimClock()
    plugin = _seeded(listen_clock) if path == "harness+memory" else None
    listener = AgentPath(provider, CaseRecords(ep.events), listen_clock, plugin)
    replayed = 0
    for sc in sorted(ep.scenarios, key=lambda s: s.request.day):
        if plugin:
            due = [m for m in ep.history if m.day <= sc.request.day][replayed:]
            for m in due:
                listen_clock.advance_to(m.day)
                listener.observe(m)
            replayed += len(due)
        results.append(Result(sc.id, path, _decide(provider, ep, sc, plugin.export() if plugin else None)))
    return results


def write_results(path: Path, results: list[Result]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r.to_json()) for r in results) + "\n", encoding="utf-8")


def read_results(path: Path) -> list[Result]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = json.loads(line)
        a = raw["answer"]
        for k in ("evidence", "tools", "recalled", "recalled_notes", "records", "violations"):
            a[k] = tuple(a.get(k, ()))
        out.append(Result(raw["scenario"], raw["path"], Answer(**a)))
    return out
