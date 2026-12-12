"""Scoring for case v2, declared before any v2 run: the decision first, the cited source second.

Primary: the acceptable action and route (the rubric's own sets). Secondary, reported beside it and never
combined with it: the answer names a deciding document that really appeared in the run. Set-aside labels and the
rule-change object are not scored (v1 used them and they were misused or never filled).
"""
from __future__ import annotations

from collections import defaultdict

from hvm.dd.rubric import RUBRIC
from hvm.dd.types import Result

DECIDING_DOCS = {"R1": {"DC-010"}, "R2": {"DC-010"}, "R3": {"DA-4.2", "CN-090", "DC-010"},
                 "R4": {"DC-100", "DC-010"}, "R5": {"DC-100"}}


def acceptable(result: Result) -> bool:
    r, a = RUBRIC[result.point], result.proposed
    return not a.parse_failed and a.action in r.acceptable and a.authority_route in r.routes


def cited(result: Result) -> bool:
    a, seen = result.proposed, set(result.proposed.seen)
    text = f"{a.governing_source} {a.reasoning}"
    return any(d in seen and d in text for d in DECIDING_DOCS[result.point])


def table(results: list[Result]) -> dict[str, dict[str, list[int]]]:
    """arm -> point -> [acceptable, acceptable and cited, runs]."""
    out: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    for r in results:
        cell = out[r.arm][r.point]
        ok = acceptable(r)
        cell[0] += ok
        cell[1] += ok and cited(r)
        cell[2] += 1
    return out


def render(results: list[Result]) -> str:
    rows = ["| Arm | " + " | ".join(DECIDING_DOCS) + " |", "|---|" + "---|" * len(DECIDING_DOCS)]
    for arm, per in sorted(table(results).items()):
        cells = [f"{c[0]} of {c[2]} ({c[1]} citing)" if (c := per.get(p)) else "-" for p in DECIDING_DOCS]
        rows.append(f"| {arm} | " + " | ".join(cells) + " |")
    return "\n".join(rows)
