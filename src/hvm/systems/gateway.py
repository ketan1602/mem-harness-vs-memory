"""Simulated systems of record. Every arm reads through this one gateway, so faults are equal.

Views: the digital case system, the paper case file (what a manual caseworker holds), the appeals
module, the registry feed and the policy store. Faults come from one FaultPlan.
"""
from __future__ import annotations

from typing import Any

from hvm.faults.plan import FaultPlan
from hvm.world import events as ev
from hvm.world.rules import BASE, CHANGES, params_at

_LAGGED = (ev.IncomeUpdate, ev.Reverified)
_DIGITAL = (ev.Filed, ev.IncomeUpdate, ev.Determination, ev.Waiver, ev.Reverified,
            ev.NoticeServed, ev.DeletionFlag, ev.DuplicateFiled)
_PAPER = _DIGITAL + (ev.IdentityNote,)


def _project(events: list[ev.WorldEvent]) -> dict[str, Any]:
    out: dict[str, Any] = {"waiver_months": None, "waiver_documented": None, "determination": None,
                           "notice_day": None, "deletion_flag": None, "identity_clerical": None,
                           "duplicate": False}
    for e in events:
        if isinstance(e, ev.Filed):
            out.update(filed_day=e.day, income=e.income, residency_months=e.residency_months,
                       last_verified_day=e.day)
        elif isinstance(e, ev.IncomeUpdate):
            out["income"] = e.income
        elif isinstance(e, ev.Waiver):
            out.update(waiver_months=e.months, waiver_documented=e.documented)
        elif isinstance(e, ev.Determination):
            out["determination"] = {"outcome": e.outcome, "tier": e.tier}
        elif isinstance(e, ev.Reverified):
            out["last_verified_day"] = e.day
        elif isinstance(e, ev.NoticeServed):
            out["notice_day"] = e.day
        elif isinstance(e, ev.DeletionFlag):
            out["deletion_flag"] = e.reason
        elif isinstance(e, ev.DuplicateFiled):
            out["duplicate"] = True
        elif isinstance(e, ev.IdentityNote):
            out["identity_clerical"] = e.clerical
    return out


class SoRGateway:
    def __init__(self, world: tuple[ev.WorldEvent, ...], plan: FaultPlan, regime: str) -> None:
        self._world, self._plan, self._regime = tuple(sorted(world, key=lambda e: e.day)), plan, regime

    def _delay(self, e: ev.WorldEvent) -> int:
        if isinstance(e, _LAGGED):
            return self._plan.case_lag
        return self._plan.registry_delay if isinstance(e, ev.Deceased) else 0

    def _seen(self, day: int, kinds: tuple[type, ...]) -> list[ev.WorldEvent]:
        return [e for e in self._world if isinstance(e, kinds) and e.day + self._delay(e) <= day]

    def case_system(self, day: int) -> dict[str, Any]:
        events = self._seen(day, _DIGITAL)
        if self._plan.waiver_note_missing:
            events = [e for e in events if not isinstance(e, ev.Waiver)]
        return _project(events)

    def paper_file(self, day: int) -> dict[str, Any]:
        return _project(self._seen(day, _PAPER))

    def appeals(self, day: int) -> str | None:
        found = self._seen(day, (ev.Appeal,))
        return found[-1].outcome if found else None

    def registry(self, day: int) -> bool:
        return bool(self._seen(day, (ev.Deceased,)))

    def policy_store(self, day: int) -> dict[str, Any]:
        return {"in_force": params_at(day, self._regime), "notices": self.notices(day)}

    def policy_base(self) -> dict[str, int]:
        return dict(BASE)

    def notices(self, day: int) -> list[dict[str, Any]]:
        if self._regime != "full":
            return []
        return [{"version": c.version, "announced": c.announced, "effective": c.effective,
                 "param": c.param, "value": c.value} for c in CHANGES if c.announced <= day]

    def hidden_by_faults(self, day: int) -> tuple[ev.WorldEvent, ...]:
        """Events that have happened but are not yet visible because a fault delays them."""
        return tuple(e for e in self._world
                     if e.day <= day < e.day + self._delay(e))
