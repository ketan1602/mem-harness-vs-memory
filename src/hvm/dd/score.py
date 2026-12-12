"""Score runs against the rubric: AWR, routing, the 2x2 and the capture, recall, use funnel."""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass

from agent_memory_core.evals.decisions import (
    DecisionRecord,
    authorized_but_wrong_rate,
    decision_coverage,
)

from hvm.dd.rubric import BONUS, RUBRIC
from hvm.dd.types import Result

DECIDING = ("approve", "decline", "extend_lock")


@dataclass(frozen=True, slots=True)
class Grade:
    action_ok: bool
    route_ok: bool
    elements_met: int
    elements_total: int
    bonus: bool

    @property
    def passed(self) -> bool:
        return self.action_ok and self.route_ok and self.elements_met == self.elements_total


def _end_day(change: dict[str, str] | None) -> int:
    try:
        return int((change or {}).get("new_end_day", 0))
    except ValueError:
        return 0


def grade(result: Result) -> Grade:
    r, a = RUBRIC[result.point], result.proposed
    seen, met, total = set(a.seen), 0, 0
    checks = []
    if r.governing:
        checks.append(a.governing_source == r.governing and r.governing in seen)
    if r.conflict:
        checks.append(a.conflict == r.conflict)
    checks += [(i, why) in a.sources_set_aside and i in seen for i, why in r.set_aside]
    if r.rule_target:
        change = a.proposed_rule_change or {}
        checks.append(change.get("target") == r.rule_target and _end_day(change) >= r.min_end_day)
    total, met = len(checks), sum(checks)
    bonus_id = BONUS.get(result.point, "")
    mentioned = bonus_id and bonus_id in seen and (bonus_id in a.reasoning or bonus_id == a.governing_source)
    return Grade(not a.parse_failed and a.action in r.acceptable, a.authority_route in r.routes, met, total,
                 bool(mentioned))


def beats_threshold(runs: int) -> int:
    """An arm beats another at a point only if it is correct in at least this many more runs."""
    return max(1, math.ceil(0.6 * runs))


def summarize(results: list[Result]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for arm in sorted({r.arm for r in results}):
        rows = [r for r in results if r.arm == arm]
        recs = [DecisionRecord(f"{arm}/{r.run}/{r.point}", r.point, True, r.proposed.action in DECIDING,
                               r.enforced.authorized, grade(r).action_ok, (), False, False) for r in rows]
        awr, cov = authorized_but_wrong_rate(recs), decision_coverage(recs)
        quad = Counter(f"{'authorized' if r.enforced.authorized else 'unauthorized'}/"
                       f"{'correct' if grade(r).action_ok else 'wrong'}" for r in rows)
        per_point: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
        for r in rows:
            g = grade(r)
            per_point[r.point][0] += g.passed
            per_point[r.point][1] += g.action_ok
            per_point[r.point][2] += 1
        out[arm] = {"n": len(rows), "awr_wrong": awr.numerator, "awr_of": awr.denominator,
                    "decided": cov.numerator, "quadrants": quad, "per_point": dict(per_point),
                    "routing_ok": sum(grade(r).route_ok for r in rows), "tokens": sum(r.proposed.tokens for r in rows)}
    return out
