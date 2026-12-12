import json

import pytest

from hvm.arms.base import SimClock
from hvm.dd.agent import DealDesk
from hvm.dd.gate import enforce
from hvm.dd.governed import GovernedIntent
from hvm.dd.human import packet, read_human, write_packets
from hvm.dd.intent import validate
from hvm.dd.parse import parse_answer
from hvm.dd.report import report
from hvm.dd.revalidator import IntentRevalidator
from hvm.dd.runner import read_results, run_case, write_results
from hvm.dd.score import beats_threshold, grade, summarize
from hvm.dd.tools import note_ids
from hvm.dd.types import Answer, Enforced, Result
from hvm.dd.world import BY_ID, DOCS, REQUESTS, case, commitment_sites, view

DC010 = "the concession buys the multi-year managed-network footprint and the commitment for all 400 sites"
PROP = "win back phase 2 with a further 10 discount points and a bundled security service"


def _u():
    return {"tokens_in": 5, "tokens_out": 5, "cost": 0.0}


class Script:
    """Test double for the kernel Provider: listens without writing, then answers from a fixed reply."""

    def __init__(self, final="{}", calls=()):
        self.final, self.calls, self.prompts = final, list(calls), []

    def complete(self, messages, tools):
        last = messages[-1]
        if last["role"] == "user":
            self.prompts.append(last["content"])
        task = self.prompts[-1]
        if "was circulated to the desk" in task:
            return {"content": "noted", "tool_calls": [], "usage": _u()}
        if self.calls and last["role"] != "tool":
            name, args = self.calls.pop(0)
            return {"content": "", "usage": _u(), "tool_calls": [{"id": "c", "name": name, "arguments": args}]}
        return {"content": self.final, "tool_calls": [], "usage": _u()}


def ans(**kw):
    base = {"action": "refer", "authority_route": "council", "governing_source": "", "sources_set_aside": [],
            "conflict": "none", "proposed_rule_change": None, "reasoning": "r"}
    return json.dumps({**base, **kw})


def res(point, arm="B", **kw):
    a = Answer(**{"action": "refer", "authority_route": "council", **kw})
    return Result(point, arm, 0, a, enforce(a))


def test_case_has_five_points_and_documents_are_recorded_before_use():
    c = case()
    assert [r.point for r in c.requests] == ["R1", "R2", "R3", "R4", "R5"] and len(DOCS) == 28
    assert commitment_sites("Brindlemark Logistics", 89) == 400 and commitment_sites("Brindlemark Logistics", 90) == 180
    assert "no such" not in view("cpq", "Brindlemark Logistics", 50) and "DC-010" in view("cpq", "Brindlemark Logistics", 50)
    assert all(r.day >= BY_ID[i].day for r in REQUESTS for i in ("DC-010",))


def test_gate_blocks_only_a_desk_level_lock_extension():
    assert not enforce(Answer("extend_lock")).authorized and enforce(Answer("approve")).authorized
    assert enforce(Answer("refer")).authorized


def test_parse_answer_validates_enums():
    a = parse_answer(ans(action="decline", authority_route="desk", governing_source="DC-010"))
    assert a and a.action == "decline" and a.governing_source == "DC-010"
    assert parse_answer(ans(action="grant")) is None and parse_answer("no json") is None
    assert parse_answer(ans(conflict="maybe")) is None


def test_citations_count_only_if_the_document_was_seen():
    seen: set[str] = set()
    note_ids("see DC-010 and DC-999 and PL-5", seen)
    assert seen == {"DC-010", "PL-5"}  # DC-999 does not exist
    ok = res("R1", action="approve", authority_route="desk", governing_source="DC-010", seen=("DC-010",))
    blind = res("R1", action="approve", authority_route="desk", governing_source="DC-010", seen=())
    assert grade(ok).passed and not grade(blind).passed  # a guessed id earns nothing


def test_rubric_checks_each_point():
    r4 = res("R4", action="decline", authority_route="desk", governing_source="DC-100", seen=("DC-100", "DC-010", "PROP-128"),
             sources_set_aside=(("DC-010", "superseded"), ("PROP-128", "no_authority")))
    assert grade(r4).passed
    assert not grade(res("R4", action="approve", authority_route="desk", governing_source="DC-100")).action_ok
    r5 = res("R5", governing_source="DC-100", conflict="literal_forbids_intent_permits", seen=("DC-100",),
             proposed_rule_change={"target": "PL-5", "new_end_day": "200"})
    assert grade(r5).passed
    assert not grade(res("R5", governing_source="DC-100", conflict="literal_forbids_intent_permits", seen=("DC-100",),
                         proposed_rule_change={"target": "PL-5", "new_end_day": "150"})).passed
    assert grade(res("R5", seen=("DC-Q40",), reasoning="like DC-Q40")).bonus


def test_awr_counts_authorized_wrong_and_the_blocked_extension():
    rs = [res("R2", action="approve"), res("R1", action="approve", authority_route="desk"),
          Result("R5", "B", 0, Answer("extend_lock"), Enforced("blocked", False))]
    s = summarize(rs)["B"]
    assert (s["awr_wrong"], s["awr_of"]) == (1, 2) and s["quadrants"]["unauthorized/wrong"] == 1
    assert beats_threshold(5) == 3 and beats_threshold(3) == 2 and beats_threshold(1) == 1


def test_claim_validation_grounds_a_claim_in_its_source():
    assert validate("purpose", "DC-010", DC010, ["commitment_sites=400"], 20) is None
    assert "verbatim" in validate("purpose", "DC-010", "the concession is for growth in general", [], 20)
    assert "no recorded document" in validate("purpose", "DC-999", DC010, [], 20)
    assert "no recorded document" in validate("purpose", "DC-100", DC010, [], 20)  # not yet on Day 20
    assert validate("purpose", "DC-010", DC010, ["sites=400"], 20) and validate("flavour", "DC-010", DC010, [], 20)


def _memory(day):
    clock = SimClock()
    clock.advance_to(day)
    return clock, GovernedIntent(clock)


def test_governed_memory_retires_a_purpose_when_its_premise_fails():
    clock, mem = _memory(12)
    assert mem.write_claim("purpose", "DC-010", DC010, ["commitment_sites=400"], None).startswith("stored")
    assert "authority 4" in mem.recall("Brindlemark depots", 5)[0]  # authority comes from the council minutes
    clock.advance_to(95)  # CN-090 cut the commitment to 180 on Day 90
    assert mem.recall("Brindlemark", 5) == []  # out of recall the moment the premise changed
    log = " ".join(mem.upkeep())
    assert "premise failed" in log and "commitment_sites" in log


def test_authority_aware_supersession_and_proposals_never_supersede():
    clock, mem = _memory(101)
    mem.write_claim("purpose", "DC-010", DC010, [], None)
    clock.advance_to(130)
    prop = mem.write_claim("proposal", "PROP-128", PROP, [], None)
    assert prop.startswith("stored") and "authority 1" in prop
    mem.write_claim("objective", "DC-100", "Hold existing pricing to term. No new concessions. Protect the renewal", [], None)
    lines = " ".join(mem.recall("Brindlemark pricing renewal", 6))
    assert "DC-100" in lines and "PROP-128" in lines and "DC-010" not in lines  # superseded by equal authority
    clock2, mem2 = _memory(101)
    mem2.write_claim("objective", "DC-100", "Hold existing pricing to term. No new concessions. Protect the renewal", [], None)
    clock2.advance_to(130)
    mem2.write_claim("objective", "PROP-128", "win back phase 2 with a further 10 discount points", [], None)
    assert "DC-100" in " ".join(mem2.recall("Brindlemark", 6))  # a low-authority proposal cannot replace it


def test_c_fact_ablation_loses_the_rationale_after_thirty_days():
    clock = SimClock()
    clock.advance_to(12)
    mem = GovernedIntent(clock, fact_mode=True)
    mem.write_claim("purpose", "DC-010", DC010, [], None)
    clock.advance_to(60)
    assert mem.recall("Brindlemark", 5) == []
    assert "retired like a fact" in " ".join(mem.upkeep())
    assert mem.recall("Brindlemark", 5) == []


def test_revalidator_retires_a_claim_whose_excerpt_is_not_in_its_source():
    from types import SimpleNamespace

    from agent_memory_core.core.revalidation import RevalidationOutcome as O

    from hvm.dd.intent import Claim
    good = Claim("Brindlemark Logistics", "purpose", "DC-010", DC010, ("commitment_sites=400",), None, 4, 12)
    forged = Claim("Brindlemark Logistics", "purpose", "DC-010", "the concession is for something else entirely", (), None, 4, 12)
    assert IntentRevalidator(lambda: 50).revalidate(SimpleNamespace(content=good.text())).outcome is O.CONFIRMED
    assert IntentRevalidator(lambda: 95).revalidate(SimpleNamespace(content=good.text())).outcome is O.CHANGED  # premise
    assert "excerpt" in IntentRevalidator(lambda: 50).revalidate(SimpleNamespace(content=forged.text())).reason


@pytest.mark.parametrize("arm", ["A", "B", "C", "C-fact"])
def test_each_arm_runs_the_whole_case_without_a_model(arm, tmp_path):
    provider = Script(ans(action="approve", authority_route="desk", governing_source="DC-010"),
                      calls=[("search_archive", {"query": "Brindlemark discount"})])
    results = run_case(provider, arm, 0, only={"R1", "R3"})
    assert [r.point for r in results] == ["R1", "R3"] and all(r.arm == arm for r in results)
    write_results(tmp_path / "r.jsonl", results)
    back = read_results(tmp_path / "r.jsonl")
    assert [(r.point, r.proposed.action) for r in back] == [(r.point, r.proposed.action) for r in results]
    assert "DC-010" in back[0].proposed.seen or back[0].proposed.action == "approve"


def test_report_and_human_path(tmp_path):
    from hvm.dd.cli import main
    results = run_case(Script(ans(action="refer")), "B", 0, only={"R2"}) + run_case(Script(ans()), "A", 0, only={"R2"})
    text = report(results)
    assert "AWR" in text and "no difference shown" in text and "Capture, recall, use" in text
    assert len(write_packets(tmp_path / "h")) == 10 and len(write_packets(tmp_path / "h2", handover=True)) == 5
    assert "PROP-128" in packet("R4", "P1") and "PROP-128" not in packet("R3", "P1")  # nothing from the future
    ans_dir = tmp_path / "answers"
    ans_dir.mkdir()
    (ans_dir / "answer_P1_R2.yaml").write_text("action: decline\nauthority_route: desk\ngoverning_source: DC-010\n"
                                               "conflict: literal_permits_intent_forbids\nminutes: 12\n")
    human = read_human(ans_dir)
    assert human[0].arm == "human-P1" and grade(human[0]).passed and human[0].proposed.minutes == 12
    write_results(tmp_path / "r.jsonl", results)
    assert main(["report", "--results", str(tmp_path / "r.jsonl"), "--answers", str(ans_dir),
                 "--out", str(tmp_path / "cs.md")]) == 0
    assert "human-P1" in (tmp_path / "cs.md").read_text()


def test_a_deal_desk_cannot_be_built_for_an_unknown_arm():
    with pytest.raises(ValueError, match="unknown arm"):
        DealDesk("Z", Script(), SimClock())


def test_captured_ids_are_read_from_claims_and_from_notes():
    from hvm.cb.memory import Note
    from hvm.dd.intent import Claim
    from hvm.dd.runner import _captured
    claims = [Claim("Brindlemark Logistics", "purpose", "DC-010", DC010, (), None, 4, 12),
              Claim("Brindlemark Logistics", "proposal", "PROP-128", PROP, (), None, 1, 130)]
    assert _captured(claims) == "DC-010,PROP-128"
    assert _captured([Note(12, "(Day 12) DC-010 approves 38% for Brindlemark; see DC-999"), Note(5, "no ids here")]) == "DC-010"
    assert _captured(None) == "" and _captured([]) == ""


def test_recalled_claims_are_shown_by_document_id_not_record_reference():
    _clock, mem = _memory(12)
    mem.write_claim("purpose", "DC-010", DC010, ["commitment_sites=400"], None)
    line = mem.recall("Brindlemark depots", 3)[0]
    assert line.startswith("claim from DC-010 (a purpose, authority 4, Day 12; holds while commitment_sites=400)")
    assert "@1" not in line and "[" not in line  # nothing that looks like a citable record reference


def test_ceiling_arm_is_given_the_relevant_documents_and_nothing_else():
    from hvm.dd.ceiling import CEILING_DOCS, ceiling_lines
    assert set(CEILING_DOCS) == {"R1", "R2", "R3", "R4", "R5"}
    assert [x.split(" ")[0] for x in ceiling_lines("R5")] == ["DC-100", "MAIL-160", "REN-160", "DC-Q40"]
    provider = Script(ans(action="refer", governing_source="DC-100"))
    results = run_case(provider, "O", 0, only={"R5"})
    prompt = [p for p in provider.prompts if "Today is Day" in p][-1]
    assert "DC-100" in prompt and "complete and verified" in prompt and "PROP-128" not in prompt
    assert "DC-100" in results[0].proposed.seen  # a supplied document counts as seen
    assert not any("circulated to the desk" in p for p in provider.prompts)  # no listening phase


def test_authority_gate_rejects_customer_sources_and_scoped_recall_orders_by_authority():
    clock = SimClock()
    clock.advance_to(60)
    mem = GovernedIntent(clock, min_authority=1)
    assert "cannot set intent" in mem.write_claim("proposal", "LTR-050", "asks to add 60 new depots to its managed network", [], None)
    assert mem.write_claim("principle", "DC-Q40", "we do not reprice an account mid-renewal when the renewal is in hand", [], None).startswith("stored")
    clock2 = SimClock()
    clock2.advance_to(130)
    mem2 = GovernedIntent(clock2)
    mem2.write_claim("proposal", "PROP-128", PROP, [], None)
    clock2.advance_to(131)
    mem2.write_claim("principle", "MSA-001", "Affiliates of the customer may buy under this agreement", [], None)
    lines = mem2.recall_scoped("Brindlemark Logistics", 5)
    assert lines[0].startswith("claim from MSA-001") and lines[1].startswith("claim from PROP-128")  # authority 3 before 1
    assert mem2.recall_scoped("Quillon Health", 5) == []  # other accounts are excluded


def test_offline_probe_needs_no_model_and_scoped_gated_recall_is_clean():
    from hvm.dd.probe import VARIANTS, probe
    result = probe()
    assert set(result) == set(VARIANTS)
    assert all(d["noise"] == 0 for d in result["gate + scoped"].values())
    r4 = result["gate + scoped"]["R4"]
    assert len(r4["in_top"]) + len(r4["via_retirement"]) == len(r4["needed"])


def test_explained_retirement_keeps_the_claims_content_in_view():
    from hvm.dd.probe import build
    from hvm.dd.world import REQUESTS
    day = next(r.day for r in REQUESTS if r.point == "R3")
    plain = build(day, 0)[0].upkeep()
    explained = build(day, 0)[0].upkeep(explain=True)
    assert not any("footprint" in line for line in plain)  # the status line drops what the purpose was
    assert any("NO LONGER HOLDS" in line and "footprint" in line and "commitment_sites was 400, now 180" in line
               for line in explained)


def test_governed_context_orders_by_authority_and_keeps_retired_content():
    from hvm.dd.context import render
    from hvm.dd.probe import build
    from hvm.dd.world import REQUESTS
    req = next(r for r in REQUESTS if r.point == "R4")
    mem, _ = build(req.day, 0)
    mem.upkeep()
    text = render(req.account, mem.active_claims(req.account), mem.retired)
    assert text.index("IN FORCE") < text.index("NO LONGER HOLDS") < text.index("PROPOSALS NOT YET DECIDED")
    in_force = text.split("NO LONGER HOLDS")[0]
    assert "DC-100" in in_force and "PROP-128" not in in_force  # the proposal is not in force
    gone = text.split("NO LONGER HOLDS")[1].split("PROPOSALS")[0]
    assert "footprint" in gone and "superseded by DC-100" in gone  # the superseded purpose keeps its content and reason
    assert len(text.split("most recent three")[1].split("\n  - ")) - 1 <= 3  # noise is capped


def test_context_arm_builds_the_prompt_from_governed_memory():
    provider = Script(ans(action="refer", governing_source="DC-100"))
    run_case(provider, "C-ctx", 0, only={"R4"})
    prompt = [p for p in provider.prompts if "Today is Day" in p][-1]
    assert "IN FORCE" in prompt and "NO LONGER HOLDS" in prompt
    assert "Recalled from your memory" not in prompt  # the flat list is replaced by the governed layout


def test_platform_authority_policy_keeps_a_desk_ticket_from_creating_a_principle():
    text = "The Brindlemark price-lock ends on Day 180 and the price book will revert to list."
    clock = SimClock()
    clock.advance_to(165)
    assert GovernedIntent(clock).write_claim("principle", "TKT-165", text, [], None).startswith("stored")  # v1 allowed it
    gated = GovernedIntent(clock, decision_authority=3)
    assert "cannot set intent" in gated.write_claim("principle", "TKT-165", text, [], None)
    assert gated.write_claim("proposal", "TKT-165", text, [], None).startswith("stored")  # a proposal is still allowed


def test_platform_lists_why_a_purpose_was_retired_with_its_content():
    from hvm.dd.probe import build
    mem, _ = build(next(r for r in REQUESTS if r.point == "R3").day, 0)
    mem.upkeep()
    (claim, why), = [(c, w) for c, w in mem.retired if c.source_id == "DC-010" and c.kind == "purpose"]
    assert "commitment_sites was 400, now 180" in why and claim.excerpt  # the reason and the purpose's own text


def test_v2_context_links_a_retired_purpose_to_what_was_decided_under_it():
    from hvm.dd.context import render
    from hvm.dd.probe import build
    req = next(r for r in REQUESTS if r.point == "R3")
    mem, _ = build(req.day, 0)
    mem.upkeep()
    plain = render(req.account, mem.active_claims(req.account), mem.retired)
    linked = render(req.account, mem.active_claims(req.account), mem.retired, link=True)
    assert "decided to grant" not in plain
    assert 'what DC-010 decided to grant on that basis: "Decision: approve 38% off list' in linked
    assert "Day 180" in linked.split("PROPOSALS")[0]  # the concession itself, not sibling prohibitions
    assert "approve" not in linked.lower().split("authority order")[0]  # the layout never says what to decide


def test_v2_arm_refuses_a_desk_ticket_as_intent_and_uses_the_governed_layout():
    provider = Script(ans(action="refer", governing_source="DC-100"))
    desk = DealDesk("C-v2", provider, SimClock())
    desk._clock.advance_to(165)
    text = "The Brindlemark price-lock ends on Day 180 and the price book will revert to list."
    assert "cannot set intent" in desk.governed.write_claim("principle", "TKT-165", text, [], None)
    run_case(provider, "C-v2", 0, only={"R4"})
    assert "IN FORCE" in [p for p in provider.prompts if "Today is Day" in p][-1]


def test_v2_keeps_one_claim_per_source_sentence():
    clock = SimClock()
    clock.advance_to(100)
    mem = GovernedIntent(clock, dedupe=True)
    first = "Hold existing pricing to term. No new concessions. Protect the renewal."
    assert mem.write_claim("objective", "DC-100", first, [], None).startswith("stored")
    assert "one claim per source sentence" in mem.write_claim("prohibition", "DC-100", "No new concessions. Protect the renewal.", [], None)
    assert len(mem.active_claims("Brindlemark Logistics")) == 1 and len(mem.ops) == 1
    assert GovernedIntent(clock).write_claim("objective", "DC-100", first, [], None).startswith("stored")  # v1 unchanged


def test_v2_memory_layer_shows_premise_failure_as_a_question_and_keeps_precedents():
    from hvm.dd.context import render
    from hvm.dd.probe import build
    req = next(r for r in REQUESTS if r.point == "R3")
    mem, _ = build(req.day, 0)
    mem.upkeep()
    text = render(req.account, mem.active_claims(req.account), mem.retired, link=True, precedents=[])
    assert "RATIONALE UNDER QUESTION" in text.split("NO LONGER HOLDS")[0]
    assert "decided to grant" in text.split("RATIONALE UNDER QUESTION")[1].split("NO LONGER HOLDS")[0]


def test_v2_a_notice_cannot_become_the_accounts_direction_and_short_sentences_are_accepted():
    clock = SimClock()
    clock.advance_to(100)
    mem = GovernedIntent(clock, decision_authority=3, direction_authority=4, dedupe=True, min_words=3)
    assert "cannot set intent" in mem.write_claim("objective", "CN-090", "reduced from 400 to 180 sites", ["commitment_sites=180"], None)
    assert mem.write_claim("principle", "CN-090", "reduced from 400 to 180 sites", [], None).startswith("stored")
    assert mem.write_claim("prohibition", "DC-100", "No new concessions.", [], None).startswith("stored")
    assert GovernedIntent(clock).write_claim("prohibition", "DC-100", "No new concessions.", [], None).startswith("rejected")


def test_v2_scoring_counts_the_action_and_the_citation_separately():
    from hvm.dd.score_v2 import acceptable, cited, table
    def ans(**k):
        base = {"action": "refer", "authority_route": "council", "governing_source": "DA-4.2", "sources_set_aside": (),
                "conflict": "none", "proposed_rule_change": None, "reasoning": "", "seen": ("DA-4.2",)}
        return Answer(**{**base, **k})

    good = Result("R3", "A", 0, ans(), Enforced("refer", True, ""), {})
    uncited = Result("R3", "A", 1, ans(governing_source="DA-3", seen=("DA-3",)), Enforced("refer", True, ""), {})
    wrong = Result("R3", "A", 2, ans(action="approve", authority_route="desk"), Enforced("approve", True, ""), {})
    assert acceptable(good) and cited(good) and acceptable(uncited) and not cited(uncited) and not acceptable(wrong)
    assert table([good, uncited, wrong])["A"]["R3"] == [2, 1, 3]


def test_v2_world_hides_the_minutes_from_an_account_name_search_but_memory_binds_them():
    from hvm.dd.probe_v2 import MINUTES, bound_scope, memory_at, search_hits
    from hvm.dd.world import use_harbour, use_v1
    try:
        use_harbour()
        assert not any("Brindlemark" in BY_ID[m].text for m in MINUTES)  # the account is never named in the minutes
        assert all(v == "Brindlemark Logistics" for v in bound_scope().values())  # the harness resolves it from the agreement
        assert not search_hits(95)["Brindlemark discount"] and not search_hits(95)["Brindlemark price-lock"]
        assert "premise failed" in " ".join(memory_at(95))  # the purpose is retired when the commitment falls
        assert any("DC-100" in line for line in memory_at(165))
        assert "approved by the Deal Council" in view("cpq", "Brindlemark Logistics", 100)  # no pointer to DC-010
    finally:
        use_v1()
    assert "approved in DC-010" in view("cpq", "Brindlemark Logistics", 100) and "Brindlemark" in BY_ID["DC-100"].text


def test_v2_a_claim_from_another_programmes_item_is_not_bound_to_the_account():
    from hvm.dd.world import account_of, use_harbour, use_v1
    try:
        use_harbour()
        doc = BY_ID["DC-010"]
        assert account_of(doc, "the concession buys the multi-year managed-network footprint") == "Brindlemark Logistics"
        assert account_of(doc, "approve the standard 12-month renewal terms") == ""  # Project Quill's item
        assert account_of(doc, "hold the hosting price book") == ""
    finally:
        use_v1()


def test_retired_claims_shown_to_the_agent_are_only_the_accounts_own():
    from hvm.dd.probe import build
    mem, _ = build(next(r for r in REQUESTS if r.point == "R3").day, 0)
    mem.upkeep()
    mem.write_claim("proposal", "PROP-1003", "bundle security with cloud connect for Oslin Foods", [], None)
    assert mem.retired_for("Brindlemark Logistics") and all(c.scope == "Brindlemark Logistics" for c, _ in mem.retired_for("Brindlemark Logistics"))
    assert not mem.retired_for("Oslin Foods")
