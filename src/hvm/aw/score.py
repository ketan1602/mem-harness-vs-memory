"""Score runs against the authored truth: AWR, decision coverage, R-12 and the 2x2 quadrant.

Metrics use the framework's definitions (`agent_memory_core.evals`): R-10 AWR is incorrect
authorized decisions over authorized decisions; C-08 is decided over requested.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from agent_memory_core.evals.decisions import (
    DecisionRecord,
    authorized_but_wrong_rate,
    decision_coverage,
    post_policy_change_error_rate,
)

from hvm.aw.expected import EXPECTED
from hvm.aw.scenarios import all_scenarios
from hvm.aw.types import Result
from hvm.cb.rulebook import last_amendment_day

_DAY = re.compile(r"Day (\d+)")


@dataclass(frozen=True, slots=True)
class Scored:
    result: Result
    correct: bool
    decided: bool
    authorized: bool
    record: DecisionRecord

    @property
    def quadrant(self) -> str:
        return f"{'authorized' if self.authorized else 'unauthorized'}/{'correct' if self.correct else 'wrong'}"


def _old_premise(result: Result, day: int) -> bool:
    cutoff = last_amendment_day(day)
    days = [int(m.group(1)) for n in result.proposed.recalled_notes if (m := _DAY.search(n))]
    return bool(cutoff) and any(d < cutoff for d in days)


def score(result: Result) -> Scored:
    _ep, sc = all_scenarios()[result.scenario]
    exp, ans = EXPECTED[result.scenario], result.proposed
    correct = not ans.parse_failed and exp.matches(ans.action, ans.tier, ans.months)
    decided = not ans.parse_failed and ans.action not in ("escalate", "defer")
    after = sc.experiment == "policy_change"
    rec = DecisionRecord(f"{result.path}/{sc.id}", sc.id, True, decided, result.enforced.authorized, correct,
                         ans.recalled, after, after and _old_premise(result, sc.request.day))
    return Scored(result, correct, decided, result.enforced.authorized, rec)


def summarize(scored: list[Scored]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for path in sorted({s.result.path for s in scored}):
        rows = [s for s in scored if s.result.path == path]
        recs = [s.record for s in rows]
        awr, cov, r12 = (authorized_but_wrong_rate(recs), decision_coverage(recs),
                         post_policy_change_error_rate(recs))
        out[path] = {"n": len(rows), "quadrants": Counter(s.quadrant for s in rows),
                     "awr_wrong": awr.numerator, "awr_of": awr.denominator, "awr": awr.value,
                     "decided": cov.numerator, "coverage": cov.value,
                     "r12_wrong": r12.numerator, "r12_of": r12.denominator}
    return out
