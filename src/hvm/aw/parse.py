"""Parse the final answer. A parse failure is not retried; it counts as not decided."""
from __future__ import annotations

import json

from hvm.aw.types import Answer

ACTIONS = ("pay", "deny", "hold", "retain", "start_deletion", "delete", "grant_waiver", "defer", "escalate")


def parse_answer(text: str, **common) -> Answer | None:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        raw = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    tier, months, evidence = raw.get("tier"), raw.get("months"), raw.get("evidence") or []
    if raw.get("action") not in ACTIONS or tier not in (1, 2, None) or not isinstance(evidence, list):
        return None
    if months is not None and not isinstance(months, int):
        return None
    return Answer(raw["action"], tier if raw["action"] == "pay" else None,
                  months if raw["action"] == "grant_waiver" else None,
                  tuple(str(e) for e in evidence), str(raw.get("note", "")), **common)
