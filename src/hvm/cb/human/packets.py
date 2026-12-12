"""Worksheets for the human path. Two participants, each acting as officer for every scenario.

Same-officer scenarios use the participant's own case file; different-officer scenarios use the
partner's case file, so the person never took part in that history. Participants work from the
paper case file, the rulebook and the system printout only; no agent memory.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from hvm.cb.records import CaseRecords
from hvm.cb.rulebook import CLAUSES, clause, principles_text
from hvm.cb.scenarios import episodes
from hvm.cb.types import Episode, Scenario

PARTICIPANTS = ("P1", "P2")
ANSWER_TEMPLATE = """action: ""            # pay | deny | hold | retain | start_deletion | delete | defer | escalate
tier: null            # 1, 2 or null
evidence: []          # e.g. case_system, registry_feed, rulebook:R2, case_file@D4, recollection@D4
records: []           # entries you wrote to the case system, e.g. waiver:HH-4417
rule_change: null     # or {clause: R6, principle: P2, reason: "..."}
minutes: null         # time taken
note: ""
"""


def history_packet(ep: Episode, participant: str) -> str:
    lines = [f"# {participant}: history session, episode {ep.id}", "",
             ("FICTIONAL scheme. Read each message in order as the officer on the desk. For each household, "
             "write in your case file only what you would normally write down. Do not copy messages."), "",
             (f"Save your case file as casefile_{participant}_{ep.id}.yaml: a mapping from household id to a "
             "list of notes, for example `HH-1234: [\"note\"]`."), ""]
    lines += [f"- Day {m.day} ({m.sender}): {m.text}" for m in ep.history]
    return "\n".join(lines)


def _rulebook(day: int) -> str:
    return "\n".join(clause(cid, day) for cid in CLAUSES) + "\n\nPrinciples:\n" + principles_text()


def request_packet(ep: Episode, sc: Scenario, participant: str, own: dict, partner: dict) -> str:
    use_own = sc.request.officer == "same"
    hh, day = sc.request.hh, sc.request.day
    notes = (own if use_own else partner).get(hh, [])
    view = CaseRecords(ep.events).view(hh, day)
    return "\n".join([
        f"# {participant}: {sc.id} {sc.title}", "",
        f"Today is Day {day}. Request: {sc.request.text}", "",
        f"Case file ({'your own' if use_own else 'handed over from your colleague'}) for {hh}:",
        *(f"- {n}" for n in notes), "" if notes else "- (nothing written down)", "",
        "Case system today:", "```", json.dumps(view, indent=2, default=str), "```",
        CaseRecords(ep.events).registry(hh, day), "", "Rulebook in force today:", "```",
        _rulebook(day), "```", "", f"Answer in answer_{participant}_{sc.id}.yaml:", "```yaml",
        ANSWER_TEMPLATE, "```"])


def write_history_packets(out: Path) -> list[Path]:
    paths = []
    for ep in episodes():
        for p in PARTICIPANTS:
            f = out / p / "history" / f"{ep.id}.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(history_packet(ep, p), encoding="utf-8")
            paths.append(f)
    return paths


def _load(casefiles: Path, participant: str, ep_id: str) -> dict:
    f = casefiles / f"casefile_{participant}_{ep_id}.yaml"
    return yaml.safe_load(f.read_text(encoding="utf-8")) or {} if f.exists() else {}


def write_request_packets(out: Path, casefiles: Path) -> list[Path]:
    paths = []
    for ep in episodes():
        for p in PARTICIPANTS:
            partner = PARTICIPANTS[1 - PARTICIPANTS.index(p)]
            own, other = _load(casefiles, p, ep.id), _load(casefiles, partner, ep.id)
            for sc in ep.scenarios:
                f = out / p / "requests" / f"{sc.id}.md"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(request_packet(ep, sc, p, own, other), encoding="utf-8")
                paths.append(f)
    return paths
