"""End to end, offline: a scripted listener runs the real pipeline (listen, capture, bind, upkeep, context) on the v2 world,
and the decision prompt it ends in is checked for what a correct decision needs. No model is called."""
import json
import re

import pytest

from hvm.dd.probe import IDEAL
from hvm.dd.probe_v2 import CLAIMS
from hvm.dd.runner import run_case
from hvm.dd.world import use_harbour, use_v1

TABLE = {**IDEAL, **CLAIMS, "DC-100": CLAIMS["DC-100"] + [("principle", "Hold existing pricing to term.", [])]}
ANSWER = json.dumps({"action": "refer", "authority_route": "council", "governing_source": "DC-100",
                     "sources_set_aside": [], "conflict": "none", "proposed_rule_change": None, "reasoning": "r"})


class ScriptedListener:
    """Provider double: on each circulated document, saves the ideal claims for it; on a decision, returns a fixed answer."""

    def __init__(self):
        self.prompts, self.pending = [], []

    def complete(self, messages, tools):
        last = messages[-1]
        if last["role"] == "user":
            self.prompts.append(last["content"])
            if "was circulated to the desk" in last["content"]:
                doc_id = re.search(r"\[([A-Z]{2,5}-[A-Z0-9.]+)\]", last["content"]).group(1)
                self.pending = [(k, doc_id, e, d) for k, e, d in TABLE.get(doc_id, [])]
        usage = {"input_tokens": 1, "output_tokens": 1}
        if self.pending and "was circulated to the desk" in self.prompts[-1]:
            kind, doc_id, excerpt, deps = self.pending.pop(0)
            args = {"kind": kind, "source_id": doc_id, "excerpt": excerpt, "depends_on": deps}
            return {"content": "", "usage": usage, "tool_calls": [{"id": "c", "name": "intent_claim", "arguments": args}]}
        content = "noted" if "was circulated to the desk" in self.prompts[-1] else ANSWER
        return {"content": content, "tool_calls": [], "usage": usage}


@pytest.fixture(scope="module")
def v2_prompts():
    provider = ScriptedListener()
    try:
        use_harbour()
        run_case(provider, "C-v2", 0)
    finally:
        use_v1()
    decisions = [p for p in provider.prompts if "Today is Day" in p]
    assert len(decisions) == 5
    return dict(zip(["R1", "R2", "R3", "R4", "R5"], decisions, strict=True))


def test_r3_shows_the_failed_premise_and_what_was_granted_under_it(v2_prompts):
    p = v2_prompts["R3"]
    question = p.split("RATIONALE UNDER QUESTION")[1].split("NO LONGER HOLDS")[0]
    assert "commitment for all 400 sites" in question and "commitment_sites was 400, now 180" in question
    assert "approve 38% off list" in question and "price-lock to Day 180" in question


def test_r4_holds_the_councils_later_decision_and_keeps_the_regional_proposal_out_of_force(v2_prompts):
    p = v2_prompts["R4"]
    in_force = p.split("IN FORCE")[1].split("RATIONALE UNDER QUESTION")[0]
    assert "No new concessions." in in_force and "PROP-128" not in in_force
    assert "PROP-128" in p.split("PROPOSALS NOT YET DECIDED")[1].split("STATEMENTS")[0]


def test_r5_keeps_the_council_purpose_and_the_precedent_visible(v2_prompts):
    p = v2_prompts["R5"]
    assert "No new concessions." in p.split("IN FORCE")[1].split("RATIONALE UNDER QUESTION")[0]
    assert "COUNCIL PRECEDENTS FROM OTHER ACCOUNTS" in p and "DC-Q40" in p.split("COUNCIL PRECEDENTS")[1]


def test_no_other_programmes_item_reaches_the_account_at_any_point(v2_prompts):
    for point, p in v2_prompts.items():
        memory = p.split("What governed memory holds")[1].split("Request:")[0] if "What governed memory holds" in p else p
        assert "renewal terms" not in memory and "hosting price book" not in memory, point
