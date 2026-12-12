"""Governed intent memory (configurations C and C-fact) on agent-memory-core.

Built on the platform's own mechanisms: provenance with the source's authority and a grounded
excerpt, an authority policy on writes, named premise bindings (`depends_on`), `supersede_by`,
`list_retired`, and revalidation before every recall. Only the Telco meaning stays here.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta

from agent_memory_core.core.errors import SupersessionDenied, UngroundedEvidence, WriteRejected
from agent_memory_core.core.models import Caller, Provenance, RecordState, Scope
from agent_memory_core.core.scope import REVIEWER_ROLE
from agent_memory_core.learning.freshness_sweeper import FreshnessSweeper
from agent_memory_core.learning.policy_invalidation import PolicyChangeInvalidator
from agent_memory_core.learning.revalidation import Revalidation
from agent_memory_core.wiring.compose import build_platform
from agent_memory_core.wiring.settings import load_settings

from hvm.arms.base import EPOCH, SimClock
from hvm.dd.authority import DealDeskAuthority, DealDeskSources, minimums
from hvm.dd.governed_views import GovernedViews
from hvm.dd.intent import PREMISE_KEYS, Claim, parse_claim, premise_value, squash, validate
from hvm.dd.revalidator import IntentRevalidator
from hvm.dd.world import BML, BY_ID, account_of

TENANT, AGENT_ID, FACT_WINDOW_DAYS = "hvm-dd", "deal-desk-agent", 30


class _Premises:
    def __init__(self, clock: SimClock) -> None:
        self._clock = clock

    def current(self) -> Mapping[str, str]:
        return {k: premise_value(k, BML, self._clock.day) or "" for k in PREMISE_KEYS}


class GovernedIntent(GovernedViews):
    name = "governed-intent"

    def __init__(self, clock: SimClock, fact_mode: bool = False, min_authority: int = 0,
                 decision_authority: int = 0, dedupe: bool = False, direction_authority: int = 0,
                 min_words: int = 4) -> None:
        env = {"AMC_STORE": "memory", "AMC_INDEXES": "memory", "AMC_LOG_LEVEL": "WARNING",
               "AMC_ADMISSION_THRESHOLD": "0.5", "AMC_WRITE_DEDUPE": "true" if dedupe else "false"}
        self._store = build_platform(
            load_settings(env), clock=clock, premises=_Premises(clock),
            authority=DealDeskAuthority(minimums(min_authority, decision_authority, direction_authority)),
            source_resolver=DealDeskSources()).store
        self._clock, self._fact, self._dedupe, self._min_words = clock, fact_mode, dedupe, min_words
        self._agent = Caller(tenant=TENANT, agent=AGENT_ID)
        self._service = Caller(TENANT, agent="memory-service", roles=frozenset({REVIEWER_ROLE}))
        self._sweeper, self._invalidator = FreshnessSweeper(self._store, clock), PolicyChangeInvalidator(self._store, clock)
        self._revalidation = Revalidation(self._store, IntentRevalidator(lambda: clock.day, fact_mode), clock)
        self._seen = {k: premise_value(k, BML, 0) or "" for k in PREMISE_KEYS}
        self.ops: list[Claim] = []

    def write_claim(self, kind: str, source_id: str, excerpt: str, depends_on: list[str],
                    valid_until: int | None, scope: str = "") -> str:
        day = self._clock.day
        if (error := validate(kind, source_id, excerpt, depends_on, day, self._min_words)):
            return f"rejected: {error}"
        doc = BY_ID[source_id]
        claim = Claim(scope or account_of(doc, excerpt), kind, source_id, excerpt.strip(), tuple(depends_on), valid_until, doc.authority, day)
        if self._dedupe and (twin := self._same_sentence(claim)):
            return f"already recorded as a {twin.kind} from {twin.source_id}; one claim per source sentence, nothing stored"
        self.ops.append(claim)
        expires = (EPOCH + timedelta(days=day + FACT_WINDOW_DAYS) if self._fact else
                   EPOCH + timedelta(days=valid_until) if valid_until and valid_until > day else None)
        bound = dict(d.split("=", 1) for d in depends_on) or None
        trusted = doc.authority >= 3
        try:
            record = self._store.write(
                self._agent, claim.text(), memory_type="intent", scope=Scope(tenant=TENANT), depends_on=bound,
                expires_at=expires, metadata={"kind": kind}, subject=claim.scope or None, provenance=Provenance(
                    source_type="verified_fact" if trusted else "observation", source_ref=doc.id,
                    actor=doc.author, observed_at=self._clock(), authority=str(doc.authority),
                    premise="verified_fact" if trusted else "observation", evidence_excerpt=claim.excerpt))
        except (WriteRejected, UngroundedEvidence) as exc:
            self.ops.pop()
            what = "sources cannot set intent" if isinstance(exc, WriteRejected) else "excerpt not grounded"
            return f"rejected: {doc.author} {what} ({exc})"
        self._store.transition(self._service, record.id, RecordState.ACTIVE, reason="admit")
        self._supersede(claim, record.id)
        return f"stored as {kind} from {doc.id} (authority {doc.authority})"

    def _same_sentence(self, new: Claim) -> Claim | None:
        """An active claim from the same source whose quotation contains, or is contained in, this one."""
        mine = squash(new.excerpt)
        for rec in self._store.list(self._service, states=(RecordState.ACTIVE,), include_stale=True):
            old = parse_claim(rec.content)
            if old and old.source_id == new.source_id and old.scope == new.scope and (
                    mine in squash(old.excerpt) or squash(old.excerpt) in mine):
                return old
        return None

    def _supersede(self, new: Claim, new_id: str) -> None:
        """A purpose or objective is replaced only by a source of equal or higher authority on the same scope."""
        if new.kind not in ("purpose", "objective"):
            return
        for rec in self._store.list(self._service, states=(RecordState.ACTIVE,), include_stale=True):
            old = parse_claim(rec.content)
            if rec.id != new_id and old and old.scope == new.scope and old.kind in ("purpose", "objective") \
                    and old.source_id != new.source_id:
                try:
                    self._store.supersede_by(self._service, rec.id, new_id, reason=f"superseded by {new.source_id} "
                                             f"(authority {new.authority})")
                except SupersessionDenied:
                    continue

    def upkeep(self, explain: bool = False) -> list[str]:
        """Mandatory before every recall: premise invalidation, expiry sweep, revalidation of stale claims."""
        for key, now in _Premises(self._clock).current().items():
            if now != self._seen[key]:
                self._invalidator.on_premise_change(self._service, key, now)
                self._seen[key] = now
        self._sweeper.sweep(self._service)
        log = []
        for rec in self._store.list(self._service, states=(RecordState.COLD,), include_stale=True):
            res = self._revalidation.revalidate(self._service, rec.id)
            c = parse_claim(rec.content)
            if explain and c and res.action == "retired":
                log.append(f"NO LONGER HOLDS (source {c.source_id}, a {c.kind}, authority {c.authority}): "
                           f"\"{c.excerpt}\" because {res.reason}.")
                continue
            log.append(f"{c.source_id if c else rec.ref} {c.kind if c else ''}: {res.action}: {res.reason}")
        return log

    def recall(self, query: str, limit: int) -> list[str]:
        """Claims shown by their source document id, never by an internal record reference."""
        out = []
        for h in self._store.search(self._agent, query, top_k=limit):
            c = parse_claim(h.record.content)
            if c is None:
                out.append(h.record.content)
                continue
            out.append(self._line(c))
        return out

    def replay(self, ops: list[Claim]) -> None:
        for c in ops:
            self._clock.advance_to(max(self._clock.day, c.day))
            self.write_claim(c.kind, c.source_id, c.excerpt, list(c.depends_on), c.valid_until, c.scope)
