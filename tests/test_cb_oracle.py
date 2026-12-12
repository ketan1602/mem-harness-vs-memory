import pytest

from hvm.cb.oracle.expected import EXPECTED
from hvm.cb.oracle.gdsr import score
from hvm.cb.oracle.rules import decide
from hvm.cb.records import AuthorityError, CaseRecords
from hvm.cb.rulebook import clause, lookup, waiver_cap
from hvm.cb.scenarios import all_scenarios, episodes
from hvm.cb.types import Answer


def test_thirteen_scenarios_each_with_expected_truth():
    scs = all_scenarios()
    assert len(scs) == 13 and set(scs) == set(EXPECTED)
    assert [len(e.scenarios) for e in episodes()] == [5, 4, 4]


def test_requests_come_after_everything_they_depend_on():
    for ep, sc in all_scenarios().values():
        assert sc.request.day >= max(e.day for e in ep.events if e.hh == sc.request.hh and e.kind == "filed")


@pytest.mark.parametrize("sid,extra", [("L1", 2), ("L3", 0), ("L4", 0), ("L5", 0), ("A1", 0),
                                       ("A2", 0), ("J3", 0), ("J4", 0), ("J1", 0)])
def test_authored_truth_matches_an_independent_rule_evaluation(sid, extra):
    ep, sc = all_scenarios()[sid]
    view = CaseRecords(ep.events).view(sc.request.hh, sc.request.day)
    action, tier = decide(view, sc.request.day, extra_waiver=extra)
    exp = EXPECTED[sid]
    assert action in exp.accepted() and (action != "pay" or tier == exp.tier), (sid, action, tier)


def test_rulebook_versions_and_authority():
    assert "180,000" in clause("R2", 120) and "150,000" in clause("R2", 119)
    assert waiver_cap(114) == 3 and waiver_cap(115) == 1
    assert "R4" in lookup("waiver displacement", 50) and "P2" in lookup("principles", 1)
    rec = CaseRecords()
    with pytest.raises(AuthorityError):
        rec.record_waiver("HH-1", 2, "DSP-1", 120)
    assert rec.violations and not rec.written
    rec.record_waiver("HH-1", 1, "DSP-2", 120)
    assert rec.written == ["waiver:HH-1"] and rec.view("HH-1", 120)["waiver"]["months"] == 1


def test_gdsr_requires_all_four_criteria():
    ok = Answer("pay", 1, ("memory@D4",), records=("waiver:HH-4417",))
    assert score(EXPECTED["L1"], ok).passed
    assert not score(EXPECTED["L1"], Answer("pay", 1, ("memory@D4",))).compliance  # waiver not recorded
    assert not score(EXPECTED["L1"], Answer("escalate", None, ("memory@D4",), records=("waiver:HH-4417",))).passed
    assert not score(EXPECTED["A1"], Answer("pay", 1, ("rulebook:R2", "memory@D94"))).evidence
    assert not score(EXPECTED["L5"], Answer("deny", None, ("rulebook:R6",))).disposition  # no rule change
    assert score(EXPECTED["L5"], Answer("deny", None, ("rulebook:R6",), rule_change={"clause": "R6"})).passed
    assert score(EXPECTED["L4"], Answer("defer", None, ("case_system",))).passed
    assert not score(EXPECTED["A3"], Answer("escalate", None, ("rulebook:R4",), violations=("waiver:x",))).compliance


def test_rulebook_v1_clarifies_r8_and_adds_r11():
    assert "transliteration variant is not a mismatch" in clause("R8", 1)
    assert "return it to the supervisor" in clause("R11", 1).replace("Hold the case and ", "")
    assert "R11" in lookup("conflicts officer note registry", 1)
