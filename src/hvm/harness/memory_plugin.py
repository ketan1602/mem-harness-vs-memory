"""`agent-memory-core` behind the kernel's `MemoryPlugin` seam.

Ungoverned apart from a freshness window (the pre-registered Harness + memory setting): admission
threshold 0, the agent promotes its own notes, timestamps only, similarity recall, TTL in days.
"""
from __future__ import annotations

from agent_memory_core.core.models import Caller, MemoryRecord, Provenance, RecordState, Scope
from agent_memory_core.wiring.compose import build_platform
from agent_memory_core.wiring.settings import load_settings

from hvm.arms.base import EPOCH, SimClock

TENANT, AGENT_ID = "hvm", "decision-agent"


def day_of(record: MemoryRecord) -> int:
    return (record.provenance.observed_at - EPOCH).days


class MemoryCorePlugin:
    name = "agent-memory-core"

    def __init__(self, clock: SimClock, ttl_days: int) -> None:
        env = {"AMC_STORE": "memory", "AMC_INDEXES": "memory", "AMC_LOG_LEVEL": "WARNING",
               "AMC_ADMISSION_THRESHOLD": "0", "AMC_FRESHNESS_DEFAULT_DAYS": str(ttl_days)}
        self._store = build_platform(load_settings(env), clock=clock).store
        self._agent, self._clock = Caller(tenant=TENANT, agent=AGENT_ID), clock
        self.recalled: dict[str, MemoryRecord] = {}

    def recall(self, query: str, limit: int) -> list[str]:
        hits = [h.record for h in self._store.search(self._agent, query, top_k=limit)]
        self.recalled = {r.ref: r for r in hits}
        return [f"[{r.ref}] (noted Day {day_of(r)}) {r.content}" for r in hits]

    def remember(self, text: str, tags: tuple[str, ...] = ()) -> None:
        record = self._store.write(
            self._agent, text, memory_type="case_note", scope=Scope(tenant=TENANT),
            provenance=Provenance(source_type="agent_conclusion", source_ref="agent-memory",
                                  actor=AGENT_ID, observed_at=self._clock(), authority="agent"))
        self._store.transition(self._agent, record.id, RecordState.ACTIVE, reason="self-admit")
