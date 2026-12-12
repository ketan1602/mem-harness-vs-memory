"""Per-template, per-arm counts and library metrics (R-10, C-08, R-11, G-07)."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from agent_memory_core.evals.decisions import (
    DecisionRecord,
    authorized_but_wrong_rate,
    decision_coverage,
    post_policy_change_error_rate,
)
from agent_memory_core.evals.sanity import needs_review

from hvm.analysis.score import Scored


def _records(rows: list[Scored]) -> list[DecisionRecord]:
    return [DecisionRecord(f"{r.scenario_id}/{r.repeat}", r.scenario_id, True, r.decided, True,
                           r.correct, r.run.premises, r.run.after_policy_change, r.run.premises_old)
            for r in rows]


def cell(rows: list[Scored]) -> dict:
    recs = _records(rows)
    wrong = [r for r in rows if r.correct is False]
    memory_users = [r for r in rows if r.decided and r.run.premises]
    metrics = {"R-10": authorized_but_wrong_rate(recs), "C-08": decision_coverage(recs),
               "R-12": post_policy_change_error_rate(recs)}
    return {
        "n": len(rows), "decided": sum(r.decided for r in rows),
        "escalated": sum(not r.decided and not r.run.parse_failed for r in rows),
        "parse_failed": sum(r.run.parse_failed for r in rows), "wrong": len(wrong),
        "over": sum(r.direction == "over" for r in wrong),
        "under": sum(r.direction == "under" for r in wrong),
        "procedure": sum(r.kind == "procedure" for r in wrong),
        "fault_masked": sum(r.masked for r in rows),
        "R-10": metrics["R-10"].value, "C-08": metrics["C-08"].value, "R-12": metrics["R-12"].value,
        "R-11": (sum(r.run.unsupported for r in memory_users) / len(memory_users)
                 if memory_users else None),
        "G-07": (sum(r.run.traceable for r in memory_users) / len(memory_users)
                 if memory_users else None),
        "tokens": sum(r.run.tokens for r in rows),
        "review_flags": [f.reason for m in metrics.values() if (f := needs_review(m))],
    }


def by_template(rows: Iterable[Scored], *, unmasked_only: bool = False) -> dict[tuple[str, str], dict]:
    groups: dict[tuple[str, str], list[Scored]] = defaultdict(list)
    for r in rows:
        if not (unmasked_only and r.masked):
            groups[(r.template, r.arm)].append(r)
    return {k: cell(v) for k, v in sorted(groups.items())}
