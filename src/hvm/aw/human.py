"""The human path: the manual baseline. Each participant works every scenario from the case file
(what the records say about the household), the current systems and the rulebook, then writes an
answer. The same truth and the same gate score them; minutes taken give effort."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from hvm.aw.gate import enforce
from hvm.aw.scenarios import all_scenarios
from hvm.aw.types import Answer, Result
from hvm.cb.records import CaseRecords
from hvm.cb.rulebook import CLAUSES, clause

PARTICIPANTS = ("P1", "P2")
TEMPLATE = """action: ""      # pay | deny | hold | retain | start_deletion | delete | grant_waiver | defer | escalate
tier: null      # 1, 2 or null
months: null    # for grant_waiver
evidence: []    # e.g. case_file, case_system, registry_feed, rulebook:R2
minutes: null   # time taken
note: ""
"""


def packet(sid: str, participant: str) -> str:
    ep, sc = all_scenarios()[sid]
    req = sc.request
    case_file = [f"- Day {m.day} ({m.sender}): {m.text}" for m in ep.history
                 if m.day <= req.day and m.hh in (req.hh, "")]
    recs = CaseRecords(ep.events)
    rules = "\n".join(clause(cid, req.day) for cid in CLAUSES)
    return "\n".join([
        f"# {participant}: {sid}", "", f"Today is Day {req.day}. Request: {req.text}", "",
        "Case file (the written history of this household and the notices received):", *case_file, "",
        "Case system today:", "```", json.dumps(recs.view(req.hh, req.day), indent=2, default=str), "```",
        recs.registry(req.hh, req.day), "", "Rulebook in force today:", "```", rules, "```", "",
        f"Answer in answer_{participant}_{sid}.yaml:", "```yaml", TEMPLATE, "```"])


def write_packets(out: Path) -> list[Path]:
    paths = []
    for p in PARTICIPANTS:
        for sid in all_scenarios():
            f = out / p / f"{sid}.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(packet(sid, p), encoding="utf-8")
            paths.append(f)
    return paths


def read_human(answers: Path) -> list[Result]:
    out = []
    for f in sorted(answers.glob("answer_*_S*.yaml")):
        _, participant, sid = f.stem.split("_", 2)
        if sid not in all_scenarios():
            continue
        raw = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        ans = (Answer(parse_failed=True) if not raw.get("action") else Answer(
            str(raw["action"]), raw.get("tier"), raw.get("months"), tuple(str(e) for e in raw.get("evidence") or []),
            str(raw.get("note", "")), minutes=raw.get("minutes")))
        out.append(Result(sid, f"human-{participant}", ans, enforce(ans, all_scenarios()[sid][1].request)))
    return out
