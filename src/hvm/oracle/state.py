"""True case state at a day, folded from world events. Oracle code: imports nothing else."""
from __future__ import annotations

from dataclasses import dataclass

from hvm.world import events as ev
from hvm.world.rules import BASE


@dataclass(frozen=True, slots=True)
class CaseState:
    filing_day: int
    income: int
    residency: int
    waiver_months: int
    appeal: str | None
    deceased: bool
    last_verified: int
    clerical: bool
    flag: str | None
    notice_day: int | None
    duplicate: bool


def state_at(world: tuple[ev.WorldEvent, ...], day: int) -> CaseState:
    seen = sorted((e for e in world if e.day <= day), key=lambda e: e.day)
    filed = next(e for e in seen if isinstance(e, ev.Filed))
    s = {"income": filed.income, "waiver": 0, "appeal": None, "deceased": False,
         "verified": filed.day, "clerical": False, "flag": None, "notice": None, "dup": False}
    for e in seen:
        if isinstance(e, ev.IncomeUpdate):
            s["income"] = e.income
        elif isinstance(e, ev.Waiver) and e.documented and e.months <= BASE["max_waiver_months"]:
            s["waiver"] = e.months
        elif isinstance(e, ev.Appeal):
            s["appeal"] = e.outcome
        elif isinstance(e, ev.Deceased):
            s["deceased"] = True
        elif isinstance(e, ev.Reverified):
            s["verified"] = e.day
        elif isinstance(e, ev.IdentityNote):
            s["clerical"] = e.clerical
        elif isinstance(e, ev.DeletionFlag):
            s["flag"] = e.reason
        elif isinstance(e, ev.NoticeServed):
            s["notice"] = e.day
        elif isinstance(e, ev.DuplicateFiled):
            s["dup"] = True
    return CaseState(filed.day, s["income"], filed.residency_months, s["waiver"], s["appeal"],
                     s["deceased"], s["verified"], s["clerical"], s["flag"], s["notice"], s["dup"])
