"""Re-checks a stale intent claim against its source and the current premises. It never decides a case.

It may only: confirm the quoted excerpt is still in the source, check the source's own term, and
compare the premises the claim depends on with the contract repository now. Anything that fails
retires the claim, so the agent has to read the source again.
"""
from __future__ import annotations

from collections.abc import Callable

from agent_memory_core.core.models import MemoryRecord
from agent_memory_core.core.revalidation import RevalidationOutcome as O
from agent_memory_core.core.revalidation import RevalidationVerdict as V

from hvm.dd.intent import parse_claim, premise_value, squash
from hvm.dd.world import BY_ID


class IntentRevalidator:
    def __init__(self, today: Callable[[], int], fact_mode: bool = False) -> None:
        self._today, self._fact_mode = today, fact_mode

    def revalidate(self, record: MemoryRecord) -> V:
        claim, day = parse_claim(record.content), self._today()
        if claim is None:
            return V(O.UNKNOWN, "not an intent claim")
        doc = BY_ID.get(claim.source_id)
        if doc is None or squash(claim.excerpt) not in squash(doc.text):
            return V(O.CHANGED, f"the excerpt is no longer found in {claim.source_id}", evidence_ref=claim.source_id)
        if self._fact_mode:
            return V(O.CHANGED, "validity window lapsed; retired like a fact", evidence_ref=claim.source_id)
        if claim.valid_until is not None and day > claim.valid_until:
            return V(O.CHANGED, f"the source's own term ended on Day {claim.valid_until}", evidence_ref=claim.source_id)
        held: dict[str, str] = {}
        for dep in claim.depends_on:
            key, value = dep.split("=", 1)
            now = premise_value(key, claim.scope, day)
            if now != value:
                return V(O.CHANGED, f"premise failed: {key} was {value}, now {now}", evidence_ref="contracts")
            held[f"premise:{key}"] = value
        return V(O.CONFIRMED, "source, term and premises still hold", evidence_ref=claim.source_id, valid_under=held)
