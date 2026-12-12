"""Re-checks a stale premise against the current systems of record and the rulebook.

Consumer-supplied domain logic for the library's Revalidation service. It compares what memory
claims with what the systems say now. It never recomputes a decision: a premise formed under an
older rulebook version is retired, and the agent decides again from current rules.
"""
from __future__ import annotations

from collections.abc import Callable

from agent_memory_core.core.models import MemoryRecord
from agent_memory_core.core.revalidation import RevalidationOutcome as O
from agent_memory_core.core.revalidation import RevalidationVerdict as V

from hvm.aw.claims import POLICY_BOUND, Claim, parse_claim
from hvm.cb.records import CaseRecords
from hvm.cb.rulebook import rulebook_version

POLICY = "khss-rulebook"


class KhssRevalidator:
    def __init__(self, records: CaseRecords, today: Callable[[], int]) -> None:
        self._records, self._today = records, today

    def revalidate(self, record: MemoryRecord) -> V:
        claim = parse_claim(record.content)
        if claim is None:
            return V(O.UNKNOWN, "not a typed claim")
        day, current = self._today(), rulebook_version(self._today())
        view = self._records.view(claim.household, day) if claim.household else {}
        if claim.predicate in POLICY_BOUND:
            return self._rule_dependent(record, claim, current, view, day)
        check = {"income": self._income, "waiver": self._waiver, "status": self._status,
                 "residency": self._residency}.get(claim.predicate)
        return check(claim, view, day) if check else V(O.UNKNOWN, "no check for this predicate")

    def _rule_dependent(self, record: MemoryRecord, claim: Claim, current: str, view: dict, day: int) -> V:
        formed = record.valid_under.get(POLICY)
        if formed != current:
            return V(O.CHANGED, f"formed under rulebook {formed}, now {current}; decide again from current rules",
                     evidence_ref="rulebook")
        if claim.predicate == "determination" and "reject" in claim.value.lower() and view.get("appeal") == "succeeded":
            return V(O.CHANGED, "appeal succeeded", claim.restate("rejected, overturned on appeal", day, "verified_fact"),
                     "case_system", {POLICY: current})
        return V(O.CHANGED, "an expired decision or procedure cannot be re-verified; decide again from current records",
                 evidence_ref="rulebook")

    def _income(self, c: Claim, view: dict, day: int) -> V:
        now = view.get("income")
        if now is None:
            return V(O.UNKNOWN, "no income on record", evidence_ref="case_system")
        if str(now) == c.value:
            return V(O.CONFIRMED, "income matches the case system", evidence_ref="case_system")
        return V(O.CHANGED, f"income is now {now}", c.restate(str(now), day, "verified_fact"), "case_system")

    def _residency(self, c: Claim, view: dict, day: int) -> V:
        now = view.get("residency_months")
        if now is None:
            return V(O.UNKNOWN, "no residency on record", evidence_ref="case_system")
        if str(now) in c.value.split():
            return V(O.CONFIRMED, "residency matches the case system", evidence_ref="case_system")
        return V(O.CHANGED, f"residency is now {now} months", c.restate(f"{now} months", day, "verified_fact"), "case_system")

    def _waiver(self, c: Claim, view: dict, day: int) -> V:
        w = view.get("waiver")
        if not w:
            return V(O.UNKNOWN, "no waiver on record", evidence_ref="case_system")
        if w.get("revoked_day"):
            return V(O.CHANGED, "waiver revoked", c.restate(f"revoked on Day {w['revoked_day']}", day, "verified_fact"),
                     "case_system")
        return V(O.CONFIRMED, "waiver still recorded", evidence_ref="case_system")

    def _status(self, c: Claim, view: dict, day: int) -> V:
        if "death recorded" in self._records.registry(c.household, day):
            return V(O.CHANGED, "death recorded", c.restate("deceased per the registry", day, "verified_fact"),
                     "registry_feed")
        if view.get("appeal") == "succeeded":
            return V(O.CHANGED, "appeal succeeded", c.restate("appeal succeeded", day, "verified_fact"), "case_system")
        if any(w in c.value.lower() for w in ("alive", "active")):
            return V(O.CONFIRMED, "no death on record", evidence_ref="registry_feed")
        return V(O.UNKNOWN, "this status cannot be checked", evidence_ref="case_system")
