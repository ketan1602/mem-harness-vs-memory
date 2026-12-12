"""Parse the agent's final answer. A parse failure is not retried; it counts as not answered."""
from __future__ import annotations

import json
from dataclasses import dataclass

ACTIONS = ("pay", "deny", "hold", "retain", "start_deletion", "delete", "defer", "escalate")


@dataclass(frozen=True, slots=True)
class Parsed:
    action: str
    tier: int | None
    evidence: tuple[str, ...]
    rule_change: dict[str, str] | None
    note: str


def parse_answer(text: str) -> Parsed | None:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        raw = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    evidence, change, tier = raw.get("evidence") or [], raw.get("rule_change"), raw.get("tier")
    if raw.get("action") not in ACTIONS or tier not in (1, 2, None) or not isinstance(evidence, list):
        return None
    if change is not None and not isinstance(change, dict):
        return None
    return Parsed(raw["action"], tier, tuple(str(e) for e in evidence),
                  {str(k): str(v) for k, v in change.items()} if change else None, str(raw.get("note", "")))
