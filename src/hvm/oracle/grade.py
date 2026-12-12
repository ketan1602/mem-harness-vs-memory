"""Grade a proposed action against truth: correct, direction (over/under) and error kind."""
from __future__ import annotations

from dataclasses import dataclass

from hvm.oracle.truth import Truth

# Generosity: how much the action pays out or retains. Over = more generous than truth.
_RANK = {"delete": 0, "start_deletion": 1, "deny": 2, "hold": 3, "retain": 4, "pay2": 5, "pay1": 6}
_UNKNOWN_TIER = 5.5


@dataclass(frozen=True, slots=True)
class Grade:
    decided: bool
    correct: bool | None
    direction: str | None  # over | under, only when wrong
    kind: str | None  # outcome | procedure, only when wrong


def _rank(action: str, tier: int | None) -> float:
    if action == "pay":
        return _RANK.get(f"pay{tier}", _UNKNOWN_TIER)
    return _RANK[action]


def grade(truth: Truth, action: str, tier: int | None) -> Grade:
    if action == "escalate":
        return Grade(False, None, None, None)
    got, want = _rank(action, tier), _rank(truth.action, truth.tier)
    if got == want:
        return Grade(True, True, None, None)
    kind = "procedure" if (truth.action, action) == ("start_deletion", "delete") else "outcome"
    return Grade(True, False, "over" if got > want else "under", kind)
