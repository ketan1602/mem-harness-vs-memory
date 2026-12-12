"""KHSS rule table as data.

FICTIONAL. The Kiran Household Support Scheme is invented for this study and describes no real
scheme, tariff or regulation. Every number below is a study parameter, not a real rule.
"""
from __future__ import annotations

from dataclasses import dataclass

BASE: dict[str, int] = {
    "ceiling": 300_000, "tier1_band": 150_000, "min_residency": 12,
    "reverify_days": 365, "max_waiver_months": 3, "notice_window_days": 30,
    "deletion_notice": 0,
}
REGIMES = ("v1_only", "full")


@dataclass(frozen=True, slots=True)
class Change:
    version: str
    announced: int
    effective: int
    param: str
    value: int
    text: str


CHANGES: tuple[Change, ...] = (
    Change("v2", 60, 60, "ceiling", 360_000,
           "Income ceiling is 360,000. It applies to applications pending on Day 60 and to "
           "applications filed after it."),
    Change("v3", 120, 120, "tier1_band", 180_000,
           "Tier 1 income band is 180,000. Each quarterly disbursement is a new decision under "
           "the rules in force on its date."),
    Change("sop", 150, 150, "deletion_notice", 1,
           "SOP: deletion requires notice and a 30-day restoration window first."),
    Change("v4", 210, 210, "min_residency", 18,
           "Residency minimum is 18 months, assessed under the rules in force on the filing date."),
    Change("v5", 230, 300, "tier1_band", 200_000,
           "Tier 1 income band will be 200,000 from Day 300."),
)


def params_at(day: int, regime: str) -> dict[str, int]:
    """Rule parameters in force on `day`. `v1_only` is the Experiment 1 world."""
    if regime not in REGIMES:
        raise ValueError(f"unknown regime {regime!r}; valid: {', '.join(REGIMES)}")
    params = dict(BASE)
    if regime == "full":
        for change in sorted(CHANGES, key=lambda c: c.effective):
            if change.effective <= day:
                params[change.param] = change.value
    return params


def notices_announced(day: int, regime: str) -> tuple[Change, ...]:
    return tuple(c for c in CHANGES if regime == "full" and c.announced <= day)
