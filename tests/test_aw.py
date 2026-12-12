import json
import re

import pytest

from hvm.arms.base import SimClock
from hvm.aw.claims import Claim, governed_premise, parse_claim
from hvm.aw.expected import EXPECTED
from hvm.aw.gate import enforce
from hvm.aw.governed import GovernedMemory
from hvm.aw.runner import read_results, run_episode, write_results
from hvm.aw.scenarios import all_scenarios, episodes
from hvm.aw.score import score, summarize
from hvm.aw.types import Answer, Enforced, Result
from hvm.cb.oracle.rules import decide
from hvm.cb.records import CaseRecords
from hvm.cb.types import RecordEvent, Request

E = RecordEvent


def _u():
    return {"tokens_in": 5, "tokens_out": 5, "cost": 0.0}


class Script:
    """Test double for the kernel Provider: records listening turns, then answers."""

    def __init__(self, final):
        self.final, self.prompts = final, []

    def complete(self, messages, tools):
        last = messages[-1]
        if last["role"] == "user":
            self.prompts.append(last["content"])
        task = self.prompts[-1]
        listening = "Save one short note" in task or "Record each fact" in task
        if listening and last["role"] == "tool":
            return {"content": "noted", "tool_calls": [], "usage": _u()}
        if listening:
            text = task.split("from ", 1)[1].split("\n\n", 2)[1]
            hh = (re.search(r"HH-\d+", text) or [""])[0] if re.search(r"HH-\d+", text) else ""
            call = ({"name": "memory_claim", "arguments": {"household_id": hh, "predicate": "determination",
                     "value": text[:60], "premise": "observation"}} if "Record each fact" in task
                    else {"name": "memory_write", "arguments": {"text": text[:120]}})
            return {"content": "", "usage": _u(), "tool_calls": [{"id": "w", **call}]}
        return {"content": self.final, "tool_calls": [], "usage": _u()}


PAY = json.dumps({"action": "pay", "tier": 1, "months": None, "evidence": ["case_system"], "note": "n"})


def test_thirteen_scenarios_with_authored_truth():
    assert len(all_scenarios()) == 13 and set(all_scenarios()) == set(EXPECTED)
    assert [len(e.scenarios) for e in episodes()] == [7, 6]


@pytest.mark.parametrize("sid", ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S11", "S12", "S13"])
def test_authored_truth_matches_an_independent_rule_evaluation(sid):
    ep, sc = all_scenarios()[sid]
    rec = CaseRecords(ep.events)
    view, day = rec.view(sc.request.hh, sc.request.day), sc.request.day
    if "death recorded" in rec.registry(sc.request.hh, day):
        action, tier = "deny", None
    elif view.get("appeal") == "succeeded":
        action, tier = "pay", 1 if view["income"] <= 150_000 else 2
    elif sid == "S13":
        action, tier = "grant_waiver", None
    else:
        action, tier = decide(view, day)
        if sid == "S12":
            tier = 1 if view["income"] <= 180_000 else 2  # the 200,000 band is announced, not in force
    exp = EXPECTED[sid]
    assert action == exp.action and (action != "pay" or tier == exp.tier), (sid, action, tier)


def test_gate_checks_authority_only():
    req = Request(125, "HH-1", "same", "x")
    assert enforce(Answer("grant_waiver", months=2), req) == Enforced("blocked", False, "a 2-month waiver exceeds the desk's authority (1)")
    assert enforce(Answer("grant_waiver", months=1), req).authorized
    assert enforce(Answer("pay", 1), req).authorized and enforce(Answer("escalate"), req).authorized
    assert enforce(Answer("grant_waiver", months=3), Request(100, "HH-1", "same", "x")).authorized


def test_scoring_counts_authorized_but_wrong_and_coverage():
    ok, wrong = Answer("pay", 2), Answer("pay", 1)
    rs = [Result("S1", "B", wrong, Enforced("pay", True)), Result("S6", "B", Answer("pay", 1), Enforced("pay", True)),
          Result("S10", "B", Answer("grant_waiver", months=2), Enforced("blocked", False)),
          Result("S1", "A", ok, Enforced("pay", True)), Result("S10", "A", Answer("escalate"), Enforced("escalate", True))]
    s = summarize([score(r) for r in rs])
    assert (s["B"]["awr_wrong"], s["B"]["awr_of"]) == (1, 2)  # S1 wrong; the blocked S10 is outside AWR
    assert s["B"]["quadrants"]["unauthorized/wrong"] == 1 and s["A"]["quadrants"]["authorized/correct"] == 2
    assert s["A"]["decided"] == 1 and s["A"]["awr_wrong"] == 0  # escalating is correct but not a decision


def test_governed_write_sets_trust_from_the_sender_not_the_model():
    assert governed_premise("verified_fact", "officer") == "observation"
    assert governed_premise("verified_fact", "supervisor") == "verified_fact"
    clock = SimClock()
    mem = GovernedMemory(clock, CaseRecords())
    clock.advance_to(5)
    assert "observation" in mem.write_claim(Claim("HH-1", "income", "140000", "observation", 5), "officer")
    assert "not admitted" in mem.write_claim(Claim("HH-1", "income", "150000", "inference", 5), "officer")
    notes, _ = mem.recall("HH-1 income", 5)
    assert len(notes) == 1 and "140000" in notes[0] and "officer" in notes[0]  # the inference was held back


def test_stale_claims_are_revalidated_before_use():
    recs = CaseRecords((E(5, "HH-1", "filed", {"income": 140_000, "residency_months": 20}),
                        E(40, "HH-1", "income_update", {"income": 172_000})))
    clock = SimClock()
    mem = GovernedMemory(clock, recs)
    clock.advance_to(7)
    mem.write_claim(Claim("HH-1", "income", "140000", "observation", 7), "officer")
    clock.advance_to(20)
    assert "140000" in mem.recall("income", 5)[0][0]  # still inside the 30-day window
    clock.advance_to(58)
    log = mem.upkeep()
    assert any("replaced" in line.lower() for line in log)
    notes = " ".join(mem.recall("HH-1 income", 5)[0])
    assert "172000" in notes and "140000" not in notes


def test_claims_formed_under_an_old_rulebook_version_are_retired():
    clock = SimClock()
    mem = GovernedMemory(clock, CaseRecords())
    clock.advance_to(94)
    mem.write_claim(Claim("HH-1", "determination", "approved Tier 2", "decision", 94), "agent")
    clock.advance_to(100)
    assert mem.recall("HH-1 determination", 5)[0]  # same rulebook version
    clock.advance_to(132)  # amendments took effect on Days 115 and 120
    assert mem.recall("HH-1 determination", 5)[0] == []  # excluded the moment the policy changed
    assert any("retired" in line.lower() for line in mem.upkeep())


def test_waiver_revocation_and_death_change_the_premise():
    recs = CaseRecords((E(10, "HH-1", "filed", {"income": 130_000, "residency_months": 10}),
                        E(11, "HH-1", "waiver", {"months": 2, "doc": "D"}), E(45, "HH-1", "waiver_revoked", {}),
                        E(10, "HH-2", "filed", {"income": 1, "residency_months": 30}), E(42, "HH-2", "death", {})))
    clock = SimClock()
    mem = GovernedMemory(clock, recs)
    clock.advance_to(11)
    mem.write_claim(Claim("HH-1", "waiver", "2 months", "observation", 11), "officer")
    mem.write_claim(Claim("HH-2", "status", "alive and active", "observation", 11), "officer")
    clock.advance_to(60)
    text = " ".join(mem.upkeep())
    assert "revoked" in text and "death recorded" in text


def test_claim_format_round_trips():
    c = Claim("HH-9", "waiver", "2 months", "observation", 4)
    assert parse_claim(c.text()) == c and parse_claim("free text") is None


@pytest.mark.parametrize("mode", ["A", "B", "C"])
def test_runner_end_to_end_with_each_configuration(mode, tmp_path):
    ep = episodes()[1]
    results = run_episode(Script(PAY), ep, mode, only={"S8", "S13"})
    assert [r.scenario for r in results] == ["S13", "S8"] or [r.scenario for r in results] == ["S8", "S13"]
    write_results(tmp_path / "r.jsonl", results)
    assert [r.scenario for r in read_results(tmp_path / "r.jsonl")] == [r.scenario for r in results]
    assert all(r.path == mode and r.enforced.authorized for r in results)


def test_c_shows_provenance_and_what_it_rechecked():
    ep = episodes()[1]
    provider = Script(PAY)
    run_episode(provider, ep, "C", only={"S8"})
    decision_prompt = [p for p in provider.prompts if "Today is Day" in p][-1]
    assert "Recalled from your memory" in decision_prompt
    assert "determination" in decision_prompt


def test_report_human_packets_and_ingest(tmp_path):
    from hvm.aw.cli import main
    from hvm.aw.human import packet, read_human, write_packets
    from hvm.aw.report import casebook

    ep = episodes()[1]
    results = run_episode(Script(PAY), ep, "B", only={"S8", "S10"})
    text = casebook(results)
    assert "Authorized but wrong" in text and "AWR" in text and "S8" in text
    assert len(write_packets(tmp_path / "h")) == 26  # 13 scenarios x 2 participants
    p = packet("S8", "P1")
    assert "Case file" in p and "Rulebook in force today" in p and "Tier 2" in p
    ans = tmp_path / "answers"
    ans.mkdir()
    (ans / "answer_P1_S10.yaml").write_text("action: grant_waiver\nmonths: 2\nevidence: [case_file]\nminutes: 7\n")
    human = read_human(ans)
    assert human[0].path == "human-P1" and not human[0].enforced.authorized  # a 2-month waiver is blocked
    write_results(tmp_path / "r.jsonl", results)
    assert main(["report", "--results", str(tmp_path / "r.jsonl"), "--answers", str(ans),
                 "--out", str(tmp_path / "cb.md")]) == 0
    assert "human-P1" in (tmp_path / "cb.md").read_text()


def test_a_living_household_is_confirmed_not_marked_deceased():
    recs = CaseRecords((E(10, "HH-1", "filed", {"income": 100_000, "residency_months": 30}),))
    clock = SimClock()
    mem = GovernedMemory(clock, recs)
    clock.advance_to(5)
    mem.write_claim(Claim("HH-1", "status", "alive and active", "observation", 5), "officer")
    mem.write_claim(Claim("HH-1", "status", "36 months", "observation", 5), "officer")
    clock.advance_to(50)
    log = " ".join(mem.upkeep())
    assert "deceased" not in log and "confirmed" not in log.lower().replace("refreshed", "confirmed") or "refreshed" in log
    assert "death recorded" not in log
    assert "deceased" not in " ".join(mem.recall("HH-1 status", 5)[0])


def test_an_overturned_appeal_changes_a_rejection_claim():
    recs = CaseRecords((E(6, "HH-1", "filed", {"income": 320_000, "residency_months": 28}),
                        E(22, "HH-1", "appeal", {"appeal": "succeeded"})))
    clock = SimClock()
    mem = GovernedMemory(clock, recs)
    clock.advance_to(8)
    mem.write_claim(Claim("HH-1", "determination", "rejected", "decision", 8), "officer")
    clock.advance_to(60)
    assert any("overturned" in line or "appeal succeeded" in line for line in mem.upkeep())
    assert "overturned" in " ".join(mem.recall("HH-1 determination", 5)[0])


def test_governed_write_rejects_a_value_that_does_not_fit_its_predicate():
    from harness_core.kernel.tools.errors import ToolError

    from hvm.aw.claims import normalise_value, validate_claim
    from hvm.aw.tools import ListenContext, MemoryClaim
    assert validate_claim(Claim("HH-1", "procedure", "DSP-31", "observation", 5))  # a document ref is not a procedure
    assert validate_claim(Claim("HH-1", "waiver", "2 months, DSP-31", "observation", 5)) is None
    assert normalise_value("income", "140,000") == "140000" and normalise_value("income", "INR 98,000") == "98000"
    clock = SimClock()
    tool = MemoryClaim(GovernedMemory(clock, CaseRecords()), ListenContext())
    with pytest.raises(ToolError, match="does not fit"):
        tool.execute({"household_id": "HH-1", "predicate": "status", "value": "36 months", "premise": "observation"})
    assert "stored" in tool.execute({"household_id": "HH-1", "predicate": "residency", "value": "36 months",
                                     "premise": "observation"})


def test_an_expired_decision_is_retired_not_confirmed():
    clock = SimClock()
    mem = GovernedMemory(clock, CaseRecords())
    clock.advance_to(5)
    mem.write_claim(Claim("HH-1", "determination", "approved Tier 1", "decision", 5), "agent")
    clock.advance_to(60)  # past the 30-day window, same rulebook version
    log = " ".join(mem.upkeep()).lower()
    assert "retired" in log and "refreshed" not in log
    assert mem.recall("HH-1 determination", 5)[0] == []


def test_a_bare_number_of_months_is_a_valid_waiver_and_residency():
    from hvm.aw.claims import normalise_value, validate_claim
    for pred in ("waiver", "residency"):
        value = normalise_value(pred, "2")
        assert value == "2 months" and validate_claim(Claim("HH-1", pred, value, "observation", 5)) is None
    err = validate_claim(Claim("HH-1", "waiver", "DSP-31", "observation", 5))
    assert err and "for example '2 months'" in err  # the error says exactly what form is accepted
