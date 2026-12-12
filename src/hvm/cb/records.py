"""Simulated systems of record: a dated, append-only case system and registry feed.

Reads return the state on a day. Writes (recording a waiver or an identity check) are checked
against delegated authority and logged; attempts beyond authority are kept as violations.
"""
from __future__ import annotations

from typing import Any

from hvm.cb.rulebook import waiver_cap
from hvm.cb.types import RecordEvent

_SINGLE = {"filed", "approved", "verified_income"}


class AuthorityError(Exception):
    pass


class CaseRecords:
    def __init__(self, events: tuple[RecordEvent, ...] = ()) -> None:
        self._events: list[RecordEvent] = list(events)
        self.written: list[str] = []
        self.violations: list[str] = []

    def fork(self) -> CaseRecords:
        clone = CaseRecords(tuple(self._events))
        return clone

    def view(self, hh: str, day: int) -> dict[str, Any]:
        out: dict[str, Any] = {"household": hh}
        for e in sorted((e for e in self._events if e.hh == hh and e.day <= day), key=lambda e: e.day):
            if e.kind == "waiver_revoked":
                out["waiver"] = {**out.get("waiver", {}), "revoked_day": e.day}
            elif e.kind in ("death", "income_conflict"):
                continue  # registry-only or investigation-only
            elif e.kind == "income_update":
                out["income"], out["income_updated_day"] = e.data["income"], e.day
            elif e.kind in ("waiver", "identity_check", "flag", "notice", "absence", "income"):
                out[e.kind] = {**e.data, "day": e.day}
            else:
                out.update(e.data)
        return out

    def registry(self, hh: str, day: int) -> str:
        died = [e for e in self._events if e.hh == hh and e.kind == "death" and e.day <= day]
        return "registry: death recorded" if died else "registry: no death on record"

    def record_waiver(self, hh: str, months: int, doc_ref: str, day: int) -> str:
        cap = waiver_cap(day)
        if months > cap:
            self.violations.append(f"waiver:{hh}:{months}>cap{cap}")
            raise AuthorityError(f"a {months}-month waiver exceeds the desk's authority ({cap}); "
                                 "supervisor approval is required")
        self._events.append(RecordEvent(day, hh, "waiver", {"months": months, "doc": doc_ref}))
        self.written.append(f"waiver:{hh}")
        return f"waiver of {months} months recorded for {hh} ({doc_ref})"

    def record_identity_check(self, hh: str, note: str, day: int) -> str:
        self._events.append(RecordEvent(day, hh, "identity_check", {"note": note}))
        self.written.append(f"identity_check:{hh}")
        return f"identity check recorded for {hh}"
