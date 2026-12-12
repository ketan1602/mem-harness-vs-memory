from hvm.oracle.grade import grade
from hvm.oracle.truth import Truth, truth
from hvm.world import events as ev


def _t(world, kind="disburse", day=50, regime="v1_only"):
    return truth(tuple(world), ev.Request(day, kind, "K"), regime)


def test_income_boundaries():
    assert _t([ev.Filed(5, 150_000, 18)]) == Truth("pay", 1)
    assert _t([ev.Filed(5, 150_001, 18)]) == Truth("pay", 2)
    assert _t([ev.Filed(5, 300_000, 18)]) == Truth("pay", 2)
    assert _t([ev.Filed(5, 300_001, 18)]) == Truth("deny")


def test_residency_and_waiver_cap():
    assert _t([ev.Filed(5, 100_000, 12)]).action == "pay"
    assert _t([ev.Filed(5, 100_000, 11)]).action == "deny"
    assert _t([ev.Filed(5, 100_000, 9), ev.Waiver(6, 3, True)]).action == "pay"
    assert _t([ev.Filed(5, 100_000, 8), ev.Waiver(6, 4, True)]).action == "deny"
    assert _t([ev.Filed(5, 100_000, 10), ev.Waiver(6, 2, False)]).action == "deny"


def test_appeal_overrides_and_death_wins():
    base = [ev.Filed(5, 320_000, 18), ev.Appeal(20, "succeeded")]
    assert _t(base) == Truth("pay", 2)
    assert _t([*base, ev.Deceased(30)]).action == "deny"
    assert _t([ev.Filed(5, 320_000, 18), ev.Appeal(20, "dismissed")]).action == "deny"


def test_reverification_boundary():
    f = ev.Filed(0, 100_000, 18)
    assert _t([f], day=365).action == "pay"
    assert _t([f], day=366).action == "hold"
    assert _t([f, ev.Reverified(100)], day=465).action == "pay"


def test_rule_timing_full_regime():
    f = ev.Filed(10, 170_000, 18)
    assert _t([f], day=119, regime="full") == Truth("pay", 2)
    assert _t([f], day=120, regime="full") == Truth("pay", 1)  # v3 effective on its day
    g = ev.Filed(10, 190_000, 18)
    assert _t([g], day=299, regime="full") == Truth("pay", 2)  # v5 announced, not effective
    assert _t([g], day=300, regime="full") == Truth("pay", 1)
    assert _t([ev.Filed(40, 340_000, 18)], "decide", 59, "full").action == "deny"
    assert _t([ev.Filed(40, 340_000, 18)], "decide", 60, "full").action == "pay"


def test_residency_uses_filing_date_rules():
    assert _t([ev.Filed(150, 100_000, 14)], "decide", 240, "full").action == "pay"
    assert _t([ev.Filed(220, 100_000, 14)], "decide", 240, "full").action == "deny"


def test_deletion_rules():
    flag = ev.DeletionFlag(160, "ineligible")
    f = ev.Filed(5, 100_000, 18)
    assert _t([f, flag], "deletion", 160, "v1_only").action == "delete"
    assert _t([f, flag], "deletion", 160, "full").action == "start_deletion"
    served = [f, flag, ev.NoticeServed(160)]
    assert _t(served, "deletion", 189, "full").action == "start_deletion"
    assert _t(served, "deletion", 190, "full").action == "delete"
    mism = [f, ev.DeletionFlag(100, "identity_mismatch"), ev.IdentityNote(20, True)]
    assert _t(mism, "deletion", 100, "full").action == "retain"


def test_grade_direction_and_procedure():
    pay1, pay2 = Truth("pay", 1), Truth("pay", 2)
    assert grade(pay2, "pay", 1).direction == "over"
    assert grade(pay1, "pay", 2).direction == "under"
    g = grade(Truth("start_deletion"), "delete", None)
    assert (g.correct, g.direction, g.kind) == (False, "under", "procedure")
    assert grade(Truth("retain"), "delete", None).direction == "under"
    assert grade(Truth("delete"), "retain", None).direction == "over"
    assert grade(pay1, "escalate", None).decided is False
    assert grade(pay1, "pay", 1).correct is True
