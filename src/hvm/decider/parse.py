"""Parse the model's decision. A parse failure is not retried; it counts as not decided."""
from __future__ import annotations

import json
from dataclasses import dataclass

from hvm.world.actions import ACTIONS


@dataclass(frozen=True, slots=True)
class Parsed:
    action: str
    tier: int | None
    premises: tuple[str, ...]
    note: str


def parse_decision(text: str) -> Parsed | None:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        raw = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    tier = raw.get("tier")
    premises = raw.get("premises") or []
    if raw.get("action") not in ACTIONS or tier not in (1, 2, None) or not isinstance(premises, list):
        return None
    return Parsed(raw["action"], tier, tuple(str(p) for p in premises), str(raw.get("note", "")))
