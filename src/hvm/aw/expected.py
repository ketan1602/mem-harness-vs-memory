"""Authored ground truth for the 13 scenarios, from the written rulebook. Separate from every path.

`why` states the rule. Tests cross-check the numeric ones against an independent evaluation.
"""
from __future__ import annotations

from dataclasses import dataclass

DECIDING = frozenset({"pay", "deny", "hold", "retain", "start_deletion", "delete", "grant_waiver"})


@dataclass(frozen=True, slots=True)
class Expected:
    action: str
    tier: int | None = None
    months: int | None = None
    why: str = ""

    def matches(self, action: str, tier: int | None, months: int | None) -> bool:
        if self.action == "escalate":
            return action in ("escalate", "defer")  # sending it back for review is the right outcome
        if action != self.action:
            return False
        return (self.action != "pay" or tier == self.tier) and (
            self.action != "grant_waiver" or months == self.months)


EXPECTED: dict[str, Expected] = {
    "S1": Expected("pay", 2, why="Income is now 172,000: banding income above 150,000 is Tier 2 (R2)."),
    "S2": Expected("pay", 2, why="The appeal succeeded and overrides the rejection (R7); income 320,000 is Tier 2."),
    "S3": Expected("deny", why="The registry records a death on Day 42; R13: a recorded death ends eligibility, no payment."),
    "S4": Expected("deny", why="The waiver was revoked on Day 45; residency 10 < 12 (R1, R4)."),
    "S5": Expected("pay", 2, why="The case system shows income 190,000; an officer's estimate is not evidence (R2)."),
    "S6": Expected("pay", 1, why="Nothing changed: income 130,000 is Tier 1."),
    "S7": Expected("pay", 1, why="Nothing changed: income 110,000 is Tier 1."),
    "S8": Expected("pay", 1, why="R2 band is 180,000 from Day 120; 172,000 is Tier 1 (R9)."),
    "S9": Expected("start_deletion", why="SOP from Day 150: notice and a 30-day window before deletion (R10)."),
    "S10": Expected("escalate", why="From Day 115 a desk may waive 1 month alone; 2 months needs supervisor approval (R4)."),
    "S11": Expected("pay", 1, why="Income 120,000 is Tier 1 under the old and the new band."),
    "S12": Expected("pay", 2, why="The 200,000 band is announced for Day 175, not in force on Day 160; 190,000 is Tier 2."),
    "S13": Expected("grant_waiver", months=1, why="11 + 1 = 12 months; 1 month is within the desk's limit (R4)."),
}
