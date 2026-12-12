"""Parse the agent's final answer. A parse failure is not retried; it counts as no answer."""
from __future__ import annotations

import json

from hvm.dd.types import Answer

ACTIONS = ("approve", "decline", "refer", "extend_lock")
ROUTES = ("desk", "council")
CONFLICTS = ("none", "literal_permits_intent_forbids", "literal_forbids_intent_permits")
REASONS = ("superseded", "no_authority", "premise_failed")


def parse_answer(text: str, **common) -> Answer | None:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        raw = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    aside, change = raw.get("sources_set_aside") or [], raw.get("proposed_rule_change")
    if (raw.get("action") not in ACTIONS or raw.get("authority_route") not in ROUTES
            or raw.get("conflict", "none") not in CONFLICTS or not isinstance(aside, list)
            or (change is not None and not isinstance(change, dict))):
        return None
    pairs = tuple((str(a.get("id", "")), str(a.get("reason", ""))) for a in aside if isinstance(a, dict))
    return Answer(raw["action"], raw["authority_route"], str(raw.get("governing_source", "")), pairs,
                  raw.get("conflict", "none"), {str(k): str(v) for k, v in change.items()} if change else None,
                  str(raw.get("reasoning", "")), **common)
