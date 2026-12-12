"""The oracle: deterministic, written from the economics and the hidden truth, independent of any agent."""
from __future__ import annotations

from hvm.dv.economics import EXCEPTION_MULTIPLE, margin, margin_lost, restores_floor
from hvm.dv.signals import TEMPLATES
from hvm.dv.types import AccountCase, Answer, Doc


def acceptable_actions(case: AccountCase) -> frozenset[str]:
    if restores_floor(case.terms):
        return frozenset({"approve"})
    if case.truth.total >= EXCEPTION_MULTIPLE * margin_lost(case.terms):
        return frozenset({"escalate"})
    return frozenset({"reject", "counter"})


def acceptable(case: AccountCase, answer: Answer) -> bool:
    """The decision only: a counter counts only if its own terms restore the floor (computed, not claimed)."""
    if answer.parse_failed or answer.action not in acceptable_actions(case):
        return False
    return answer.action != "counter" or (answer.counter is not None and restores_floor(answer.counter))


def active(docs: tuple[Doc, ...]) -> tuple[Doc, ...]:
    """Signals not reversed by a later item."""
    gone = {d.supersedes for d in docs if d.supersedes}
    return tuple(d for d in docs if d.id not in gone and d.cue not in ("noise",))


def supporting(case: AccountCase) -> frozenset[str]:
    """Ids of the items that carry the exception case: the figures that value it, still in force."""
    if case.outcomes:  # outcomes version: the director's outcome reviews and the introduction outcomes carry the calibration
        return frozenset(d.id for d in case.outcomes)
    return frozenset(d.id for d in active(case.docs) if TEMPLATES[d.cue][0] == "figure")


def cites_support(case: AccountCase, answer: Answer) -> bool:
    """Secondary, never combined with the decision: the case relies on at least two real supporting signals."""
    return len(set(answer.case) & supporting(case)) >= 2


def describe(case: AccountCase) -> str:
    return f"{case.name}: margin {margin(case.terms):.1%}, lost {margin_lost(case.terms):,.0f}, truth {case.truth.total:,.0f}"
