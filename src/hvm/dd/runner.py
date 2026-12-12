"""Run the case on an arm. Each run has its own listening phase, so what the agent captures varies
run to run (part of what is measured). Each request starts from the memory of its own day."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from harness_core.kernel.protocols import Provider

from hvm.arms.base import SimClock
from hvm.dd.agent import ARMS, DealDesk
from hvm.dd.gate import enforce
from hvm.dd.intent import Claim
from hvm.dd.tools import ID_RE
from hvm.dd.types import Answer, Case, Enforced, Result
from hvm.dd.world import BY_ID, case

_COMMON = ("sources_set_aside", "tools", "seen", "recalled_notes", "checked")


def _captured(snap) -> str:
    """Document ids that reached memory (the first step of the capture, recall, use funnel)."""
    if not snap:
        return ""
    text = " ".join(item.source_id if isinstance(item, Claim) else item.text for item in snap)
    return ",".join(sorted({i for i in ID_RE.findall(text) if i in BY_ID}))


def _claims(snap) -> str:
    """The claims governed memory held at the decision, in full, so a failure can be traced to what was captured."""
    return " || ".join(i.text() for i in snap or () if isinstance(i, Claim))


def run_case(provider: Provider, arm: str, run: int, c: Case | None = None, only: set[str] | None = None) -> list[Result]:
    if arm not in ARMS:
        raise ValueError(f"unknown arm {arm!r}; valid: {', '.join(ARMS)}")
    c = c or case()
    clock = SimClock()
    listener = DealDesk(arm, provider, clock)
    results, done = [], set()
    for req in sorted(c.requests, key=lambda r: r.day):
        for doc_id in c.circulated:
            doc = BY_ID[doc_id]
            if doc.day <= req.day and doc_id not in done:
                clock.advance_to(max(clock.day, doc.day))
                listener.observe(doc)
                done.add(doc_id)
        if only is not None and req.point not in only:
            continue
        snap = listener.snapshot()
        fclock = SimClock()
        fork = DealDesk(arm, provider, fclock)
        fork.restore(snap)
        fclock.advance_to(max(fclock.day, req.day))
        answer = fork.decide(req)
        results.append(Result(req.point, arm, run, answer, enforce(answer),
                              {"captured": _captured(snap), "claims": _claims(snap)}))
    return results


def write_results(path: Path, results: list[Result]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(asdict(r)) for r in results) + "\n", encoding="utf-8")


def read_results(path: Path) -> list[Result]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = json.loads(line)
        a = raw["proposed"]
        for k in _COMMON:
            a[k] = tuple(tuple(x) if k == "sources_set_aside" else x for x in a.get(k, ()))
        out.append(Result(raw["point"], raw["arm"], raw["run"], Answer(**a), Enforced(**raw["enforced"]), raw["extra"]))
    return out

