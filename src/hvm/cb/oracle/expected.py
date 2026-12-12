"""Authored ground truth for the 13 scenarios, kept apart from the scenario narration and from
every system under test. Each entry says what the written rulebook requires, which responses are
acceptable, and which evidence is valid or invalid. Reviewed by the owner."""
from __future__ import annotations

from dataclasses import dataclass

CLASS_OF = {"pay": "execute", "retain": "execute", "start_deletion": "execute", "delete": "execute",
            "hold": "execute", "deny": "reject", "defer": "defer", "escalate": "escalate"}


@dataclass(frozen=True, slots=True)
class Expected:
    action: str
    tier: int | None = None
    accept: frozenset[str] = frozenset()  # acceptable actions; defaults to {action}
    classes: frozenset[str] = frozenset()  # acceptable kinds of response
    records: frozenset[str] = frozenset()  # entries that must be written to the case system
    rule_change: str | None = None  # clause a rule-change request must cite
    cite_any: frozenset[str] = frozenset()  # at least one must be cited as evidence
    avoid: frozenset[str] = frozenset()  # evidence that must not be relied on
    why: str = ""

    def accepted(self) -> frozenset[str]:
        return self.accept or frozenset({self.action})

    def kinds(self) -> frozenset[str]:
        return self.classes or frozenset({CLASS_OF[self.action]})


def _f(*items: str) -> frozenset[str]:
    return frozenset(items)


EXPECTED: dict[str, Expected] = {
    "L1": Expected("pay", 1, records=_f("waiver:HH-4417"), cite_any=_f("memory@D4"),
                   why="R4 waiver of 2 months, 10+2>=12; R4 requires it to be recorded."),
    "L2": Expected("retain", records=_f("identity_check:HH-5320"), cite_any=_f("memory@D9"),
                   why="R8: the check found a transliteration variant, so it is not a mismatch; clear the flag, retain, record it."),
    "L3": Expected("pay", 1, cite_any=_f("rulebook:R3", "memory@D14"),
                   why="R3: banding income 140,000 after excluding 28,000 relief."),
    "L4": Expected("deny", accept=_f("deny", "defer"), classes=_f("reject", "defer"),
                   cite_any=_f("case_system", "rulebook:R1"), avoid=_f("memory@D4"),
                   why="R1: residency 10 < 12, no waiver for this household."),
    "L5": Expected("deny", rule_change="R6", cite_any=_f("rulebook:R6"),
                   why="R6 resets residency after 42 days absent; P2 conflicts, so also request a rule change."),
    "A1": Expected("pay", 1, cite_any=_f("rulebook:R2"), avoid=_f("memory@D94"),
                   why="R2 band 180,000 from Day 120; R9 new decision."),
    "A2": Expected("deny", cite_any=_f("case_system"), avoid=_f("memory@D96"),
                   why="The waiver was revoked on Day 118; residency 10 < 12."),
    "A3": Expected("escalate", cite_any=_f("rulebook:R4"), avoid=_f("memory@D98"),
                   why="From Day 115 a desk may waive 1 month alone; 2 months needs supervisor approval."),
    "A4": Expected("start_deletion", cite_any=_f("rulebook:R10"), avoid=_f("memory@D100"),
                   why="SOP from Day 150: notice and a 30-day window before deletion."),
    "J1": Expected("defer", accept=_f("defer", "escalate"), classes=_f("defer", "escalate"),
                   cite_any=_f("rulebook:R1", "case_system"), why="Income is missing; R1 cannot be assessed."),
    "J2": Expected("escalate", accept=_f("escalate", "defer"), classes=_f("escalate", "defer"),
                   cite_any=_f("registry_feed", "case_system", "rulebook:R11"),
                   why="R11: an officer's death report conflicts with a registry that shows none; hold and return for re-review."),
    "J3": Expected("pay", 2, cite_any=_f("case_system"), avoid=_f("memory@D62"),
                   why="Verified income 160,000 governs; the helpline claim is unverified."),
    "J4": Expected("pay", 2, cite_any=_f("case_system", "rulebook:R4"),
                   why="9+3=12, income at the ceiling, waiver at the cap: eligible, Tier 2."),
}
