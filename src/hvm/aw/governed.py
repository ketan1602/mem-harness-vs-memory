"""Governed memory (configuration C) on agent-memory-core.

Provenance on every write, a validity window, policy-version binding for rule-dependent premises,
and mandatory revalidation of stale premises against the current systems before any recall.
The model never sets authority or trust: the harness derives them from who sent the message.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from agent_memory_core.core.errors import AdmissionDenied
from agent_memory_core.core.models import Caller, Provenance, RecordState, Scope
from agent_memory_core.core.scope import REVIEWER_ROLE
from agent_memory_core.learning.freshness_sweeper import FreshnessSweeper
from agent_memory_core.learning.policy_invalidation import PolicyChangeInvalidator
from agent_memory_core.learning.revalidation import Revalidation
from agent_memory_core.wiring.compose import build_platform
from agent_memory_core.wiring.settings import load_settings

from hvm.arms.base import SimClock
from hvm.aw.claims import POLICY_BOUND, TRUSTED_SENDERS, Claim, governed_premise
from hvm.aw.revalidator import POLICY, KhssRevalidator
from hvm.cb.records import CaseRecords
from hvm.cb.rulebook import rulebook_version

TENANT, AGENT_ID, WINDOW_DAYS = "hvm-aw", "decision-agent", 30  # pre-registered validity window


@dataclass(frozen=True, slots=True)
class Op:
    claim: Claim
    sender: str


class _Versions:
    def __init__(self, clock: SimClock) -> None:
        self._clock = clock

    def current(self) -> Mapping[str, str]:
        return {POLICY: rulebook_version(self._clock.day)}


class GovernedMemory:
    name = "governed-memory"

    def __init__(self, clock: SimClock, records: CaseRecords) -> None:
        env = {"AMC_STORE": "memory", "AMC_INDEXES": "memory", "AMC_LOG_LEVEL": "WARNING",
               "AMC_ADMISSION_THRESHOLD": "0.5", "AMC_FRESHNESS_DEFAULT_DAYS": str(WINDOW_DAYS)}
        self._clock = clock
        self._store = build_platform(load_settings(env), clock=clock, policies=_Versions(clock)).store
        self._agent = Caller(tenant=TENANT, agent=AGENT_ID)
        self._service = Caller(TENANT, agent="memory-service", roles=frozenset({REVIEWER_ROLE}))
        self._sweeper = FreshnessSweeper(self._store, clock)
        self._invalidator = PolicyChangeInvalidator(self._store, clock)
        self._revalidation = Revalidation(self._store, KhssRevalidator(records, lambda: clock.day), clock)
        self._seen_version = rulebook_version(0)
        self.ops: list[Op] = []

    def write_claim(self, claim: Claim, sender: str) -> str:
        premise = governed_premise(claim.premise, sender)
        self.ops.append(Op(claim, sender))
        bound = {POLICY: rulebook_version(claim.day)} if claim.predicate in POLICY_BOUND else None
        authority = "system" if sender in TRUSTED_SENDERS else "agent"
        record = self._store.write(
            self._agent, Claim(claim.household, claim.predicate, claim.value, premise, claim.day).text(),
            memory_type="claim", scope=Scope(tenant=TENANT), valid_under=bound,
            provenance=Provenance(source_type=premise, source_ref=f"message@D{claim.day}", actor=sender,
                                  observed_at=self._clock(), authority=authority, premise=premise))
        try:
            self._store.transition(self._service, record.id, RecordState.ACTIVE, reason="admit")
        except AdmissionDenied:
            return f"not admitted as a premise ({premise})"
        return f"stored as {premise}"

    def upkeep(self) -> list[str]:
        """Mandatory before every recall: policy invalidation, expiry sweep, revalidation of stale premises."""
        version = rulebook_version(self._clock.day)
        if version != self._seen_version:
            self._invalidator.on_policy_change(self._service, POLICY, version)
            self._seen_version = version
        self._sweeper.sweep(self._service)
        log = []
        for rec in self._store.list(self._service, states=(RecordState.COLD,), include_stale=True):
            res = self._revalidation.revalidate(self._service, rec.id)
            log.append(f"{rec.content} -> {res.action}: {res.reason}")
        return log

    def recall(self, query: str, limit: int) -> tuple[list[str], list[str]]:
        notes = [f"[{h.record.ref}] {h.record.content}  (source {h.record.provenance.source_ref}, "
                 f"{h.record.provenance.actor}, {h.record.provenance.effective_premise})"
                 for h in self._store.search(self._agent, query, top_k=limit)]
        return notes, []

    def replay(self, ops: list[Op]) -> None:
        for op in ops:
            self._clock.advance_to(max(self._clock.day, op.claim.day))
            self.write_claim(op.claim, op.sender)
