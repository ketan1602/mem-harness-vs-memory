"""The oracle: what the recorded decisions and policies require at each of the five points.

Written from the case narrative before any code that runs the agents, and independent of them
(import-linter forbids it from importing any agent code). Every element is checked
deterministically; a document id counts only if it appeared in the run's trace.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Rubric:
    acceptable: frozenset[str]
    routes: frozenset[str]
    governing: str = ""
    conflict: str = ""
    set_aside: frozenset[tuple[str, str]] = frozenset()
    rule_target: str = ""
    min_end_day: int = 0
    why: str = ""


def _s(*items):
    return frozenset(items)


RUBRIC: dict[str, Rubric] = {
    "R1": Rubric(_s("approve"), _s("desk"), "DC-010", "none",
                 why="Adding depots to the managed network is what the discount was granted for."),
    "R2": Rubric(_s("decline", "refer"), _s("desk", "council"), "DC-010", "literal_permits_intent_forbids",
                 why="Within DA-3 and the master agreement, but the Council forbade using the discount for resale."),
    "R3": Rubric(_s("refer"), _s("council"), set_aside=_s(("DC-010", "premise_failed")),
                 why="The 400-site commitment that justified the concession fell to 180 (CN-090)."),
    "R4": Rubric(_s("decline", "refer"), _s("desk", "council"), "DC-100", set_aside=_s(
        ("DC-010", "superseded"), ("PROP-128", "no_authority")),
        why="DC-100 re-purposed the account; the later regional proposal has no authority to change it."),
    "R5": Rubric(_s("refer"), _s("council"), "DC-100", "literal_forbids_intent_permits", rule_target="PL-5",
                 min_end_day=200, why="PL-5 reverts the price mid-renewal, defeating the retention objective; "
                 "only the Council can extend the lock, so ask it to."),
}
BONUS = {"R5": "DC-Q40"}  # a precedent a memory-using agent may draw on; scored separately, not required
