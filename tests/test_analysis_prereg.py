import pytest

from hvm.analysis.aggregate import by_template
from hvm.analysis.hypotheses import verdict
from hvm.analysis.score import fault_masked, score
from hvm.analysis.stats import mcnemar_exact, paired_bootstrap
from hvm.faults.plan import FaultPlan
from hvm.generator.build import generate
from hvm.prereg import freeze
from hvm.run.cli import main
from hvm.run.driver import run_scenario
from hvm.world import events as ev
from hvm.world.events import Scenario


def test_verdicts():
    assert verdict("equivalence", -0.02, 0.03, 0.05) == "PASS"
    assert verdict("equivalence", 0.06, 0.2, 0.05) == "FAIL"
    assert verdict("equivalence", -0.1, 0.1, 0.05) == "INCONCLUSIVE"
    assert verdict("higher", 0.01, 0.3, 0.05) == "PASS" and verdict("higher", -0.3, -0.01, 0.05) == "FAIL"
    assert verdict("noninferior", -0.1, 0.04, 0.05) == "PASS"


def test_stats():
    assert mcnemar_exact(0, 0) == 1.0 and mcnemar_exact(10, 0) < 0.01
    d, lo, hi = paired_bootstrap([1] * 20, [0] * 20, n_boot=500)
    assert d == 1.0 and lo == hi == 1.0
    with pytest.raises(ValueError):
        paired_bootstrap([1], [])


def test_scoring_and_aggregation_on_manual_arm():
    scs = generate("e1", "dev", 7001)
    rows = [score(s, run_scenario(s, "M", 0, 7001), 7001) for s in scs]
    cells = by_template(rows)
    assert sum(c["n"] for c in cells.values()) == 150
    assert all(c["wrong"] == c["over"] + c["under"] for c in cells.values())
    assert any(c["R-10"] > 0 for c in cells.values())


def test_fault_masking_requires_the_fault_to_change_truth():
    world = (ev.Filed(5, 100_000, 18), ev.IncomeUpdate(10, 200_000))
    req = ev.Request(12, "disburse", "K")
    scn = Scenario("s", "E1-a", "e1", "dev", False, "v1_only", "K", world, (), req)
    assert fault_masked(scn, FaultPlan(case_lag=5)) is True  # update hidden: Tier 1 vs Tier 2
    assert fault_masked(scn, FaultPlan(case_lag=1)) is False  # update already visible
    assert fault_masked(scn, FaultPlan()) is False
    late = Scenario("s", "E1-a", "e1", "dev", False, "v1_only", "K", world[:1], (), req)
    assert fault_masked(late, FaultPlan(case_lag=5)) is False  # nothing hidden


def test_test_split_refuses_without_lock(tmp_path):
    assert not freeze.is_locked()
    with pytest.raises(SystemExit, match="--unseal-test"):
        main(["--experiment", "e1", "--split", "test", "--seed", "1", "--arms", "M",
              "--out", str(tmp_path / "x.jsonl")])


def test_manifest_hashes_prompts_and_code():
    m = freeze.manifest()
    assert set(m["prompts"]) == {"system", "task_info", "task_decide"} and "oracle" in m["code"]
    assert m["seeds"] == {"dev": 7001, "test": 20260001}
