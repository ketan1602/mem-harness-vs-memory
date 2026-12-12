"""Signal memory (arm C) on agent-memory-core: one record per saved signal, bound to its account as the subject,
a later item that reverses an earlier one retires it through `supersede_by`, and the picture is read back by subject."""
from __future__ import annotations

from agent_memory_core.core.errors import SupersessionDenied, UngroundedEvidence, WriteRejected
from agent_memory_core.core.models import Caller, Provenance, RecordState, Scope
from agent_memory_core.core.scope import REVIEWER_ROLE
from agent_memory_core.wiring.compose import build_platform
from agent_memory_core.wiring.settings import load_settings

from hvm.arms.base import SimClock
from hvm.dv.track import calibrated_premises, director_summary, intro_summary
from hvm.dv.world import World

TENANT = "hvm-dv"
AUTHORITY = {"finance": 3, "account_director": 2, "desk": 2, "customer": 1, "public": 1}  # by who wrote it, not where it is filed


class _Authority:
    def minimum_authority(self, memory_type: str, kind: str | None) -> int:
        return 0

    def authority_of(self, provenance: Provenance) -> int:
        return int(provenance.authority) if provenance.authority.isdigit() else 0


class _Sources:
    def __init__(self, world: World) -> None:
        self._world = world

    def excerpt_in_source(self, source_ref: str, excerpt: str) -> bool:
        doc = self._world.by_id.get(source_ref.split("#")[0])  # a unit id is the document id plus a path
        return doc is not None and " ".join(excerpt.lower().split()) in " ".join(doc.text.lower().split())


class SignalMemory:
    def __init__(self, world: World, clock: SimClock) -> None:
        env = {"AMC_STORE": "memory", "AMC_INDEXES": "memory", "AMC_LOG_LEVEL": "WARNING", "AMC_ADMISSION_THRESHOLD": "0.5"}
        self._store = build_platform(load_settings(env), clock=clock, authority=_Authority(), source_resolver=_Sources(world)).store
        self._world, self._clock = world, clock
        self._agent = Caller(tenant=TENANT, agent="deal-desk-agent")
        self._service = Caller(TENANT, agent="memory-service", roles=frozenset({REVIEWER_ROLE}))
        self._rec: dict[str, str] = {}
        self.ops: list[tuple[str, str, str]] = []  # (doc id, excerpt, supersedes), for replay and reporting
        self.log: list[str] = []

    def write_signal(self, doc_id: str, excerpt: str, supersedes: str = "") -> str:
        doc = self._world.by_id.get(doc_id)
        if doc is None or doc.day > self._clock.day or not self._world.subject_of(doc):
            return f"rejected: no recorded item {doc_id!r} about a customer; use the id shown in square brackets"
        if doc_id in self._rec:
            return f"already recorded from {doc_id}"
        if len(excerpt.split()) < 3:
            return "rejected: the excerpt must be a verbatim quotation of at least three words"
        account = self._world.subject_of(doc)
        try:
            rec = self._store.write(
                self._agent, f"{account} | {doc_id} | {excerpt.strip()}", memory_type="evidence", scope=Scope(tenant=TENANT),
                subject=account, metadata={"kind": "signal"}, provenance=Provenance(
                    source_type=doc.system, source_ref=doc_id, actor=doc.author, observed_at=self._clock(),
                    authority=str(AUTHORITY[doc.author]), premise="observation", evidence_excerpt=excerpt.strip()))
        except (WriteRejected, UngroundedEvidence) as exc:
            return f"rejected: {exc}"
        self._store.transition(self._service, rec.id, RecordState.ACTIVE, reason="admit")
        self._rec[doc_id] = rec.id
        self.ops.append((doc_id, excerpt, supersedes))
        return f"saved {doc_id}" + self._supersede(supersedes, rec.id, doc_id)

    def _supersede(self, old_doc: str, new_id: str, new_doc: str) -> str:
        if not old_doc or old_doc not in self._rec:
            return "" if not old_doc else f"; {old_doc} is not in memory, nothing reversed"
        try:
            self._store.supersede_by(self._service, self._rec[old_doc], new_id, reason=f"reversed by {new_doc}")
        except SupersessionDenied as exc:
            return f"; not reversed: {exc}"
        return f"; reversed {old_doc}"

    def lost(self) -> list[str]:
        return []

    def missed(self) -> list[str]:
        return [d.id for d in self._world.circulated(self._clock.day)
                if d.cue != "noise" and self._world.subject_of(d) and d.id not in self._rec]

    def picture(self, account: str) -> tuple[list[tuple[str, str]], list[tuple[str, str, str]]]:
        """(in force: doc id, excerpt, newest first), (reversed: doc id, excerpt, reason)."""
        live = [r.content.split(" | ", 2)[1:] for r in self._store.list(self._service, subject=account, states=(RecordState.ACTIVE,))]
        gone = [(*r.record.content.split(" | ", 2)[1:], r.reason) for r in self._store.list_retired(self._service)
                if r.record.subject == account and r.record.state is RecordState.DEPRECATED]
        by_day = lambda i: -self._world.by_id[i[0]].day
        return sorted(((a, b) for a, b in live), key=by_day), sorted(gone, key=by_day)

    def render_case(self, case) -> str:
        """The account's picture, then the track record of the director who made its estimate and the introduction outcomes."""
        parts = [self.render(case.name)]
        if case.director:
            parts += [self.render(case.director, f"account director {case.director}'s outcome reviews"), self.render("introductions", "introduction outcomes")]
            reviews = [self._world.by_id[i].text for i, _ in self.picture(case.director)[0]]
            intros = [self._world.by_id[i].text for i, _ in self.picture("introductions")[0]]
            parts += [s for s in (director_summary(reviews, case.director), intro_summary(intros)) if s]
            raw = next((self._world.by_id[i].value for i, _ in self.picture(case.name)[0] if self._world.by_id[i].cue == "risk_d"), None)
            parts += calibrated_premises(reviews, intros, case.director, raw)
        return "\n".join(parts)

    def render(self, account: str, what: str = "") -> str:
        live, gone = self.picture(account)
        fmt = lambda i, t: f"  - {i} (Day {self._world.by_id[i].day}, {self._world.by_id[i].system}): \"{t}\""
        return "\n".join([f"What you recorded about {what or account} as items arrived (data, newest first):",
                          *([fmt(i, t) for i, t in live] or ["  (nothing)"]), "Reversed by a later item:",
                          *([fmt(i, t) + f" ({why})" for i, t, why in gone] or ["  (none)"])])
