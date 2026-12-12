"""Read the participants' answer files into the same Answer type the agent paths produce."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from hvm.cb.runner import Result
from hvm.cb.scenarios import all_scenarios
from hvm.cb.types import Answer

_MEMORY_LIKE = re.compile(r"^(?:case_file|recollection|memory)@(D\d+)$")


def normalise(item: str) -> str:
    """A person's recollection or case-file note counts as the same evidence as a recalled note."""
    item = item.strip()
    m = _MEMORY_LIKE.match(item)
    return f"memory@{m.group(1)}" if m else item


def read_answer(path: Path) -> Answer:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not raw.get("action"):
        return Answer(parse_failed=True)
    change = raw.get("rule_change")
    return Answer(str(raw["action"]), raw.get("tier"), tuple(normalise(str(e)) for e in raw.get("evidence") or []),
                  {str(k): str(v) for k, v in change.items()} if change else None, str(raw.get("note", "")),
                  records=tuple(str(r) for r in raw.get("records") or []))


def read_human(answers: Path) -> list[Result]:
    out = []
    for f in sorted(answers.glob("answer_*_*.yaml")):
        _, participant, sid = f.stem.split("_", 2)
        if sid in all_scenarios():
            out.append(Result(sid, f"human-{participant}", read_answer(f)))
    return out
