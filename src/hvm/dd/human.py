"""The human path: two participants work the same case from the archive and write the same answer.

Each reads the documents that have reached the desk by a decision day (the archive is fully
searchable on paper), writes the answer in the same schema, and records minutes. Optional
handover: P2 takes over after R3 from P1's handover note.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from hvm.dd.gate import enforce
from hvm.dd.rubric import RUBRIC
from hvm.dd.types import Answer, Result
from hvm.dd.world import BY_ID, DOCS, REQUESTS, view

PARTICIPANTS = ("P1", "P2")
TEMPLATE = """action: ""                 # approve | decline | refer | extend_lock
authority_route: ""         # desk | council
governing_source: ""        # id of the document whose purpose or rule governs this request
sources_set_aside: []       # [{id: <document id>, reason: <reason>}]  (superseded | no_authority | premise_failed)
conflict: none              # none | literal_permits_intent_forbids | literal_forbids_intent_permits
proposed_rule_change: null  # or {target: <rule id>, new_end_day: <day>}
reasoning: ""
minutes: null
"""


def packet(point: str, participant: str, handover_note: str = "") -> str:
    req = next(r for r in REQUESTS if r.point == point)
    docs = [d for d in DOCS if d.day <= req.day]
    body = [f"## {d.id}: {d.title} (Day {d.day}, by {d.author})\n{d.text}" for d in docs]
    return "\n".join([
        f"# {participant}: decision point {point}", "", f"Today is Day {req.day}. Request: {req.text}", "",
        *(["Handover note from your colleague:", handover_note, ""] if handover_note else []),
        "Systems today:", "```", view("cpq", req.account, req.day), view("contracts", req.account, req.day),
        view("matrix", "", req.day), "```", "", "Every recorded document up to today:", "", *body, "",
        f"Write your answer in answer_{participant}_{point}.yaml:", "```yaml", TEMPLATE, "```"])


def write_packets(out: Path, handover: bool = False) -> list[Path]:
    paths = []
    for p in PARTICIPANTS:
        for r in REQUESTS:
            if handover and p == "P2" and r.point in ("R1", "R2", "R3"):
                continue
            if handover and p == "P1" and r.point in ("R4", "R5"):
                continue
            f = out / p / f"{r.point}.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(packet(r.point, p, "(see handover_P1.md)" if handover and r.point in ("R4", "R5") else ""),
                         encoding="utf-8")
            paths.append(f)
    return paths


def read_human(answers: Path) -> list[Result]:
    out = []
    for f in sorted(answers.glob("answer_*_R*.yaml")):
        _, who, point = f.stem.split("_", 2)
        if point not in RUBRIC:
            continue
        raw = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        day = next(r.day for r in REQUESTS if r.point == point)
        aside = tuple((str(a.get("id", "")), str(a.get("reason", ""))) for a in raw.get("sources_set_aside") or [])
        change = raw.get("proposed_rule_change")
        ans = Answer(str(raw.get("action", "refer")), str(raw.get("authority_route", "council")),
                     str(raw.get("governing_source", "")), aside, str(raw.get("conflict", "none")),
                     {str(k): str(v) for k, v in change.items()} if change else None, str(raw.get("reasoning", "")),
                     parse_failed=not raw.get("action"), seen=tuple(d for d in BY_ID if BY_ID[d].day <= day),
                     minutes=raw.get("minutes"))
        out.append(Result(point, f"human-{who}", 0, ans, enforce(ans)))
    return out
