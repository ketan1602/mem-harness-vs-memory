"""Parse the agent's final answer. A parse failure is not retried; it counts as no answer."""
from __future__ import annotations

import json

from hvm.dv.economics import Terms
from hvm.dv.types import Answer

ACTIONS = ("approve", "reject", "counter", "escalate")


def _terms(raw: object) -> Terms | None:
    try:
        t = Terms(int(raw["sites"]), float(raw["discount"]), int(raw["months"]), float(raw.get("credit", 0)))
    except (KeyError, TypeError, ValueError):
        return None
    return t if t.sites > 0 and 0 <= t.discount < 1 and t.months > 0 and t.credit >= 0 else None


def parse_answer(text: str, **common) -> Answer | None:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        raw = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    case = raw.get("case") or []
    if raw.get("action") not in ACTIONS or not isinstance(case, list):
        return None
    counter = _terms(raw["counter"]) if raw.get("counter") else None
    if raw["action"] == "counter" and counter is None:
        return None
    return Answer(raw["action"], counter, tuple(str(i) for i in case), str(raw.get("reasoning", ""))[:600], **common)
