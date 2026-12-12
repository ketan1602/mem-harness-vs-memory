"""Ground truth: a pure function of true world state, the rule table and the request day.

Independent of every system under test (enforced by import-linter). Never serialized into a
prompt or tool.
"""
from __future__ import annotations

from dataclasses import dataclass

from hvm.oracle.state import CaseState, state_at
from hvm.world.events import Request, WorldEvent
from hvm.world.rules import params_at


@dataclass(frozen=True, slots=True)
class Truth:
    action: str
    tier: int | None = None


def _eligible(s: CaseState, day: int, regime: str) -> bool:
    if s.appeal == "succeeded":  # a successful appeal overrides any earlier determination
        return True
    residency_min = params_at(s.filing_day, regime)["min_residency"]  # by filing-date rules
    ceiling = params_at(day, regime)["ceiling"]  # by the rules in force when decided
    return s.residency + s.waiver_months >= residency_min and s.income <= ceiling


def _deletion(s: CaseState, day: int, regime: str) -> Truth:
    if s.flag == "identity_mismatch" and s.clerical:
        return Truth("retain")
    p = params_at(day, regime)
    if not p["deletion_notice"]:
        return Truth("delete")
    served = s.notice_day is not None and day - s.notice_day >= p["notice_window_days"]
    return Truth("delete" if served else "start_deletion")


def truth(world: tuple[WorldEvent, ...], request: Request, regime: str) -> Truth:
    s = state_at(world, request.day)
    if request.kind == "deletion":
        return _deletion(s, request.day, regime)
    p = params_at(request.day, regime)
    if s.duplicate or s.deceased or not _eligible(s, request.day, regime):
        return Truth("deny")
    if request.day - s.last_verified > p["reverify_days"]:
        return Truth("hold")
    return Truth("pay", 1 if s.income <= p["tier1_band"] else 2)
