"""Arm C on the platform's calibration: notes are captured with their numbers, promoted, calibrated by the module, and the agent is
shown the calibrated premise (the figure to use, with its evidence) instead of the stated one. The study supplies only the meaning
(the ontology file) and an extractor that reads each note's figures; the aggregation, interval and cap are the module's."""
from __future__ import annotations

from pathlib import Path

from agent_memory_core.core.models import Caller, RecordState, Scope
from agent_memory_core.core.scope import REVIEWER_ROLE
from agent_memory_core.core.units import Claim, Unit
from agent_memory_core.learning.calibrated_premise import calibrated_premise
from agent_memory_core.learning.capture import capture_units
from agent_memory_core.wiring.compose import build_platform
from agent_memory_core.wiring.maintain_env import MaintainSettings
from agent_memory_core.wiring.maintenance import run_maintenance
from agent_memory_core.wiring.settings import load_settings

from hvm.arms.base import SimClock
from hvm.dv.memory import AUTHORITY, TENANT, _Authority, _Sources
from hvm.dv.types import AccountCase, Doc
from hvm.dv.world import World

EX = "urn:example:"
REVIEW, FORECAST, REFERRAL = EX + "Review", EX + "Forecast", EX + "Referral"
ESTIMATED, HAPPENED, STATED, FORECASTER, INTRODUCED, CONVERTED = (
    EX + n for n in ("estimated", "happened", "stated", "forecaster", "introduced", "converted"))
ONTOLOGY = Path(__file__).with_name("calibration.ttl")
PLANNING_CONVERSION = 0.30
INPUT = {"spend": "spend", "years": "years", "risk_d": "estimate", "risk_d_update": "estimate", "intro": "intro", "reach": "reach"}
LABEL = {"spend": "annual spend", "years": "years to run", "estimate": "the account director's churn estimate",
         "reach": "each introduced firm's annual spend (a public source)"}


def claim_for(doc: Doc, excerpt: str) -> Claim:
    """The consumer's extractor: attach each note's figures as fields; the module never parses prose.

    The claim's text is the whole note, not the listener's excerpt: the module treats observations with the same text as one, and finds
    records by their text, so a short shared excerpt ("It left.") would collapse four reviews into one and hide the record from recall."""
    if doc.cue.startswith("outcome"):
        return Claim(doc.text, REVIEW, excerpt, fields={ESTIMATED: str(doc.value), HAPPENED: str(doc.cue == "outcome_left").lower()})
    if doc.cue == "intro_outcome":
        return Claim(doc.text, REFERRAL, excerpt, fields={INTRODUCED: str(int(doc.value)), CONVERTED: str(int(doc.aux))})
    if doc.cue in ("risk_d", "risk_d_update"):
        return Claim(doc.text, FORECAST, excerpt, fields={STATED: str(doc.value), FORECASTER: doc.director})
    return Claim(doc.text, None, excerpt)


class _Extractor:
    def __init__(self, doc: Doc, excerpt: str) -> None:
        self._claim = claim_for(doc, excerpt)

    def extract(self, unit):
        return [self._claim]


class _Subject:
    def __init__(self, subject: str) -> None:
        self._subject = subject

    def subject_of(self, unit, claim=None):
        return self._subject


class CalibratedMemory:
    def __init__(self, world: World, clock: SimClock) -> None:
        env = {"AMC_STORE": "memory", "AMC_INDEXES": "memory", "AMC_LOG_LEVEL": "WARNING", "AMC_ADMISSION_THRESHOLD": "0.5",
               "AMC_CALIBRATION_ONTOLOGY_PATH": str(ONTOLOGY)}
        self._platform = build_platform(load_settings(env), clock=clock, authority=_Authority(), source_resolver=_Sources(world))
        self._store, self._world, self._clock, self._scope = self._platform.store, world, clock, Scope(tenant=TENANT)
        self._agent = Caller(tenant=TENANT, agent="deal-desk-agent")
        self._reviewer = Caller(TENANT, agent="memory-service", roles=frozenset({REVIEWER_ROLE}))
        self._saved: set[str] = set()
        self._rec: dict[str, str] = {}  # document id -> record id, to retire an estimate that a later one replaces
        self.ops: list[tuple[str, str, str]] = []
        self.log: list[str] = []  # every save attempt with what the module did, so a missing note can be traced
        self._replaced: set[str] = set()

    def write_signal(self, doc_id: str, excerpt: str, supersedes: str = "") -> str:
        doc = self._world.by_id.get(doc_id)
        subject = self._world.subject_of(doc) if doc else ""
        if doc is None or doc.day > self._clock.day or not subject:
            return f"rejected: no recorded item {doc_id!r} about a customer; use the id shown in square brackets"
        if doc_id in self._saved:
            return f"already recorded from {doc_id}"
        if len(excerpt.split()) < 3:
            return "rejected: the excerpt must be a verbatim quotation of at least three words"
        unit = Unit(f"{doc_id}#1", doc_id, doc.text, span=(0, len(doc.text)))
        report = capture_units(self._store, self._agent, [unit], _Extractor(doc, excerpt.strip()), _Subject(subject), memory_type="SEMANTIC",
                               actor=doc.author, authority=str(AUTHORITY[doc.author]), source_type=doc.system, clock=self._clock, scope=self._scope)
        self.log.append(f"{doc_id}:written={len(report.written)},reused={len(report.reused)},refused={len(report.refused)},"
                        f"failed={len(report.failed_units)},unbound={report.unbound}")
        if report.refused:
            return f"rejected: {report.refused[0][1]}"
        if not report.written and not report.reused:
            return f"rejected: nothing was written for {doc_id}"
        for rec in self._store.list(self._agent, states=(RecordState.CANDIDATE,), limit=1000):
            self._store.transition(self._reviewer, rec.id, RecordState.ACTIVE, reason="desk note reviewed")
            self._rec[rec.provenance.source_ref.split("#")[0]] = rec.id
        if doc_id not in self._rec:
            self.log.append(f"{doc_id}:not promoted")
            return f"rejected: {doc_id} was written but could not be promoted"
        self._saved.add(doc_id)
        self.ops.append((doc_id, excerpt, supersedes))
        return f"saved {doc_id}" + self._supersede(supersedes, doc_id)

    def _supersede(self, old_doc: str, new_doc: str) -> str:
        if not old_doc or old_doc not in self._rec:
            return "" if not old_doc else f"; {old_doc} is not in memory, nothing replaced"
        try:
            self._store.supersede_by(self._reviewer, self._rec[old_doc], self._rec[new_doc], reason=f"replaced by {new_doc}")
            self._replaced.add(old_doc)
        except Exception as exc:  # noqa: BLE001 - report why, the save itself stands
            return f"; not replaced: {type(exc).__name__}"
        return f"; replaced {old_doc}"

    def missed(self) -> list[str]:
        """Items the desk received about a subject that were never saved (a capture miss), in date order."""
        return [d.id for d in self._world.circulated(self._clock.day)
                if d.cue != "noise" and self._world.subject_of(d) and d.id not in self._saved]

    def lost(self) -> list[str]:
        """Items reported as saved that are not in force in the store and were not replaced by a later one."""
        held = {i for s in {self._world.subject_of(self._world.by_id[i]) for i in self._saved} for i, _ in self._notes(s)}
        return sorted(self._saved - held - self._replaced)

    def _notes(self, subject: str) -> list[tuple[str, str]]:
        rows = [(r.provenance.source_ref.split("#")[0], r.content) for r in
                self._store.list(self._reviewer, subject=subject, states=(RecordState.ACTIVE,), limit=1000)]
        rows = [r for r in rows if r[0] in self._world.by_id]  # the module's own calibration records are not desk notes
        return sorted(rows, key=lambda r: -self._world.by_id[r[0]].day)

    def render(self, subject: str, what: str = "") -> str:
        lines = [f'  - {i} (Day {self._world.by_id[i].day}, {self._world.by_id[i].system}): "{t}"' for i, t in self._notes(subject)]
        return "\n".join([f"What you recorded about {what or subject} as items arrived (data, newest first):", *(lines or ["  (nothing)"])])

    def premises(self, case: AccountCase) -> list[str]:
        run_maintenance(self._store, MaintainSettings((self._scope,), ("calibration",), 1000, None), self._clock, self._platform.calibration_rules)
        hits = [h for h in self._platform.recall(self._agent, case.name, top_k=30) if h.scored.record.subject == case.name and h.premise]
        rule = next(r for r in self._platform.calibration_rules.rules() if r.kind == REFERRAL)
        intro = calibrated_premise(self._store, self._agent, rule, "introductions", self._scope, PLANNING_CONVERSION)
        lines = ["Churn estimate on this request: " + hits[0].premise.text] if hits else []
        return lines + ["Share of introduced firms who become customers: " + intro.text]

    def not_held(self, case: AccountCase) -> list[str]:
        """Inputs the Council's valuation needs that memory does not hold for this account (its own coverage, not a decision)."""
        held = {INPUT[self._world.by_id[i].cue] for i, _ in self._notes(case.name) if self._world.by_id[i].cue in INPUT}
        need = [k for k in ("spend", "years", "estimate") if k not in held]
        return [LABEL[k] for k in need + (["reach"] if "intro" in held and "reach" not in held else [])]

    def render_case(self, case: AccountCase) -> str:
        parts = [self.render(case.name)]
        if case.director:
            parts += ["Calibrated premises, built by memory from the outcome reviews you recorded (use these in place of the stated figures):",
                      *("  - " + p for p in self.premises(case))]
            if (missing := self.not_held(case)):
                parts.append("Not held by memory (the Council's valuation needs them): " + "; ".join(missing) + ".")
        return "\n".join(parts)
