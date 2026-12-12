"""Run case v3 on an arm: the desk listens to its own systems as items arrive, then decides each account's request."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from harness_core.kernel.protocols import Provider

from hvm.arms.base import SimClock
from hvm.dv.agent import ARMS, Lens
from hvm.dv.economics import Terms
from hvm.dv.types import Answer
from hvm.dv.world import World


@dataclass(frozen=True, slots=True)
class Result:
    account: str
    arm: str
    run: int
    seed: int
    answer: Answer
    held: str = ""  # what memory held at the decision (for tracing a failure)
    listen_tokens: int = 0  # tokens spent building memory over the whole run (the same on each of its results)
    listen_items: int = 0  # items the listener read
    round: int = 1  # 1 for the first request, 2 for the same account asking again
    missed: str = ""  # ids of items about a subject that the listener never saved (a capture miss)
    lost: str = ""  # ids reported as saved that are not held (written but not in force)
    saves: str = ""  # every save attempt and what the module did, for tracing


def run_case(provider: Provider, arm: str, run: int, seed: int, only: set[str] | None = None, outcomes: bool = False,
             rounds: int = 1) -> list[Result]:
    if arm not in ARMS:
        raise ValueError(f"unknown arm {arm!r}; valid: {', '.join(ARMS)}")
    world, clock = World(seed, outcomes), SimClock()
    desk = Lens(arm, provider, world, clock)
    for doc in world.circulated(max(c.day for c in world.cases)):
        clock.advance_to(max(clock.day, doc.day))
        desk.observe(doc)
    results = _decide_round(desk, world, clock, world.cases, arm, run, seed, only, 1)
    if rounds > 1 and world.cases2:
        seen = {d.id for d in world.circulated(max(c.day for c in world.cases))}
        for doc in world.circulated(max(c.day for c in world.cases2)):
            if doc.id not in seen:
                clock.advance_to(max(clock.day, doc.day))
                desk.observe(doc)
        results += _decide_round(desk, world, clock, world.cases2, arm, run, seed, only, 2)
    return results


def _decide_round(desk, world, clock, cases, arm, run, seed, only, round_no) -> list[Result]:
    results = []
    for case in cases:
        if only is not None and case.name not in only:
            continue
        clock.advance_to(max(clock.day, case.day))
        held = desk.memory.render_case(case) if desk.memory else ""
        results.append(Result(case.name, arm, run, seed, desk.decide(case), held, desk.listen_tokens, desk.listen_items,
                              round_no, ",".join(desk.memory.missed()) if desk.memory else "",
                              ",".join(desk.memory.lost()) if desk.memory else "", ";".join(desk.memory.log) if desk.memory else ""))
    return results


def write_results(path: Path, results: list[Result]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(asdict(r)) for r in results) + "\n", encoding="utf-8")


def read_results(path: Path) -> list[Result]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = json.loads(line)
        a = raw["answer"]
        a["counter"] = Terms(**a["counter"]) if a.get("counter") else None
        a["case"], a["tools"] = tuple(a["case"]), tuple(a["tools"])
        out.append(Result(**{**raw, "answer": Answer(**a)}))
    return out
