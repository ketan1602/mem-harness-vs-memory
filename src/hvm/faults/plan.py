"""Seeded fault plan. One plan per scenario, computed before any arm runs, applied to all arms."""
from __future__ import annotations

import random
from dataclasses import dataclass

from hvm.world import events as ev
from hvm.world.events import Scenario

# Declared fault rates (pre-registered). A fault can only fire where a relevant event exists.
PROFILES: dict[str, dict[str, float]] = {
    "launch": {"case_lag": 0.40, "registry_delay": 0.40, "waiver_note_missing": 0.80},  # primary
    "mature": {"case_lag": 0.10, "registry_delay": 0.10, "waiver_note_missing": 0.80},  # sensitivity
}
LAG_DAYS = {"case_lag": (5, 30), "registry_delay": (10, 60)}


@dataclass(frozen=True, slots=True)
class FaultPlan:
    case_lag: int = 0  # days before IncomeUpdate and Reverified reach the case records
    registry_delay: int = 0  # days before a Deceased event reaches the registry feed
    waiver_note_missing: bool = False  # waiver absent from the digital case system only


def plan_for(scn: Scenario, master_seed: int, profile: str = "launch") -> FaultPlan:
    if profile not in PROFILES:
        raise ValueError(f"unknown fault profile {profile!r}; valid: {', '.join(PROFILES)}")
    rates = PROFILES[profile]
    rng = random.Random(f"{master_seed}:fault:{scn.id}")
    draws = {k: (rng.random(), rng.randint(*LAG_DAYS.get(k, (0, 0)))) for k in rates}
    kinds = {type(e) for e in scn.world}
    relevant = {
        "case_lag": bool(kinds & {ev.IncomeUpdate, ev.Reverified}),
        "registry_delay": ev.Deceased in kinds,
        "waiver_note_missing": ev.Waiver in kinds,
    }
    fires = {k: relevant[k] and draws[k][0] < rates[k] for k in rates}
    return FaultPlan(
        case_lag=draws["case_lag"][1] if fires["case_lag"] else 0,
        registry_delay=draws["registry_delay"][1] if fires["registry_delay"] else 0,
        waiver_note_missing=fires["waiver_note_missing"],
    )
