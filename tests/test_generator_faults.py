import pytest

from hvm.faults.plan import FaultPlan, plan_for
from hvm.generator.build import CONTROLS, PER_TEMPLATE, generate
from hvm.oracle.truth import truth
from hvm.systems.gateway import SoRGateway
from hvm.world import events as ev


def test_counts_and_controls():
    for exp, n_templates in (("e1", 6), ("e2", 5), ("dev", 2)):
        scs = generate(exp, "dev", 7001)
        assert len(scs) == n_templates * PER_TEMPLATE
        assert sum(s.is_control for s in scs) == n_templates * CONTROLS


def test_deterministic_and_seed_sensitive():
    assert generate("e1", "dev", 7001) == generate("e1", "dev", 7001)
    assert generate("e1", "dev", 7001) != generate("e1", "dev", 7002)


def test_test_split_is_sealed():
    with pytest.raises(PermissionError):
        generate("e1", "test", 20260001)
    assert generate("e1", "test", 20260001, allow_test=True)


def test_truth_never_in_the_trace():
    for s in generate("e1", "dev", 7001) + generate("e2", "dev", 7001):
        text = " ".join(m.text for m in s.trace).lower()
        assert truth(s.world, s.request, s.regime).action not in ("start_deletion",) or "start_deletion" not in text


def test_every_scenario_ends_with_one_request_after_its_messages():
    for s in generate("e2", "dev", 7001):
        assert [m.kind for m in s.trace].count("request") == 1 and s.trace[-1].kind == "request"
        assert all(m.day <= s.request.day for m in s.trace)


def test_fault_plan_is_deterministic_and_arm_independent():
    s = next(x for x in generate("e1", "dev", 7001) if x.template == "E1-b" and not x.is_control)
    assert plan_for(s, 7001) == plan_for(s, 7001)
    gw1, gw2 = (SoRGateway(s.world, plan_for(s, 7001), s.regime) for _ in range(2))
    day = s.request.day
    assert gw1.case_system(day) == gw2.case_system(day)


def test_faults_fire_only_where_relevant_and_hide_data():
    plans = [(s, plan_for(s, 7001)) for s in generate("e1", "dev", 7001)]
    assert all(p == FaultPlan() for s, p in plans if s.template == "E1-f")
    assert any(p.waiver_note_missing for s, p in plans if s.template == "E1-b")
    s = ev.Filed(5, 100_000, 18)
    gw = SoRGateway((s, ev.IncomeUpdate(10, 200_000)), FaultPlan(case_lag=10), "v1_only")
    assert gw.case_system(15)["income"] == 100_000 and gw.case_system(20)["income"] == 200_000
    assert len(gw.hidden_by_faults(15)) == 1
    dead = SoRGateway((s, ev.Deceased(10)), FaultPlan(registry_delay=20), "v1_only")
    assert not dead.registry(25) and dead.registry(30)


def test_waiver_note_missing_only_in_digital_system():
    w = (ev.Filed(5, 100_000, 10), ev.Waiver(6, 2, True))
    gw = SoRGateway(w, FaultPlan(waiver_note_missing=True), "v1_only")
    assert gw.case_system(10)["waiver_months"] is None
    assert gw.paper_file(10)["waiver_months"] == 2


def test_fault_profiles_declared_and_launch_exposes_more():
    from hvm.faults.plan import PROFILES
    assert PROFILES["launch"]["case_lag"] == 0.40 and PROFILES["mature"]["case_lag"] == 0.10
    scs = generate("e1", "dev", 7001)
    n = lambda prof: sum(plan_for(s, 7001, prof).case_lag > 0 for s in scs)
    assert n("launch") > n("mature")
    with pytest.raises(ValueError, match="unknown fault profile"):
        plan_for(scs[0], 7001, "nope")
