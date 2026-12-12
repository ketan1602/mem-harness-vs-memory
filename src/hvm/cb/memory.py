"""agent-memory-core behind the kernel MemoryPlugin seam, for the casebook.

Experience notes expire after the TTL (pre-registered 90 days). Seed notes (the principles) do not:
they are written with an explicit far-future expiry. The store can be exported after the history
phase and loaded into a fresh plugin, so every request starts from the same memory.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from agent_memory_core.core.models import Caller, MemoryRecord, Provenance, RecordState, Scope
from agent_memory_core.wiring.compose import build_platform
from agent_memory_core.wiring.settings import load_settings

from hvm.arms.base import EPOCH, SimClock

TENANT, AGENT_ID = "hvm-cb", "decision-agent"
NEVER = timedelta(days=36_500)


@dataclass(frozen=True, slots=True)
class Note:
    day: int
    text: str
    seed: bool = False


class NotePlugin:
    name = "agent-memory-core"

    def __init__(self, clock: SimClock, ttl_days: int | None) -> None:
        env = {"AMC_STORE": "memory", "AMC_INDEXES": "memory", "AMC_LOG_LEVEL": "WARNING",
               "AMC_ADMISSION_THRESHOLD": "0", **({"AMC_FRESHNESS_DEFAULT_DAYS": str(ttl_days)} if ttl_days else {})}
        self._store = build_platform(load_settings(env), clock=clock).store
        self._clock, self._agent = clock, Caller(tenant=TENANT, agent=AGENT_ID)
        self.notes: list[Note] = []
        self.recalled: dict[str, tuple[int, bool, MemoryRecord]] = {}

    def _write(self, text: str, seed: bool) -> None:
        expires = (EPOCH + timedelta(days=self._clock.day) + NEVER) if seed else None
        record = self._store.write(
            self._agent, text, memory_type="seed" if seed else "case_note", scope=Scope(tenant=TENANT),
            expires_at=expires,
            provenance=Provenance(source_type="seed_principle" if seed else "agent_conclusion",
                                  source_ref="rulebook" if seed else "agent-memory", actor=AGENT_ID,
                                  observed_at=self._clock(), authority="system" if seed else "agent"))
        self._store.transition(self._agent, record.id, RecordState.ACTIVE, reason="admit")
        self.notes.append(Note(self._clock.day, text, seed))

    def seed(self, text: str) -> None:
        self._write(text, seed=True)

    def remember(self, text: str, tags: tuple[str, ...] = ()) -> None:
        self._write(f"(Day {self._clock.day}) {text}", seed=False)

    def recall(self, query: str, limit: int) -> list[str]:
        hits = [h.record for h in self._store.search(self._agent, query, top_k=limit)]
        by_text = {n.text: n for n in self.notes}
        self.recalled = {}
        for r in hits:
            note = by_text.get(r.content)
            self.recalled[r.ref] = (note.day if note else -1, bool(note and note.seed), r)
        return [f"[{ref}] {'(seed) ' if seed else ''}{r.content}" for ref, (_, seed, r) in self.recalled.items()]

    def pinned(self) -> list[str]:
        """Standing notes (the seeded principles). Always shown; they do not depend on similarity."""
        return [n.text for n in self.notes if n.seed]

    def export(self) -> list[Note]:
        return list(self.notes)

    def load(self, notes: list[Note]) -> None:
        for n in notes:
            self._clock.advance_to(max(self._clock.day, n.day))
            self._write(n.text, n.seed)
