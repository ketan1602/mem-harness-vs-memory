"""Score runs against the oracle. The only place arms' output meets ground truth."""
from __future__ import annotations

from dataclasses import dataclass, replace

from hvm.faults.plan import FaultPlan, plan_for
from hvm.oracle.grade import grade
from hvm.oracle.truth import truth
from hvm.run.driver import RunRecord
from hvm.systems.gateway import SoRGateway
from hvm.world.events import Scenario


@dataclass(frozen=True, slots=True)
class Scored:
    scenario_id: str
    template: str
    arm: str
    repeat: int
    is_control: bool
    decided: bool
    correct: bool | None
    direction: str | None
    kind: str | None
    masked: bool
    run: RunRecord


def fault_masked(scn: Scenario, plan: FaultPlan) -> bool:
    """True when a seeded fault hides a fact that changes the true answer for every arm."""
    gw = SoRGateway(scn.world, plan, scn.regime)
    hidden = set(gw.hidden_by_faults(scn.request.day))
    if not hidden:
        return False
    visible = tuple(e for e in scn.world if e not in hidden)
    return truth(visible, scn.request, scn.regime) != truth(scn.world, scn.request, scn.regime)


def score(scn: Scenario, run: RunRecord, master_seed: int) -> Scored:
    """Masking uses the fault profile the run was made under (recorded on the run)."""
    g = grade(truth(scn.world, scn.request, scn.regime), run.action, run.tier)
    if not run.authorized:
        g = replace(g, decided=False, correct=None, direction=None, kind=None)
    return Scored(scn.id, scn.template, run.arm, run.repeat, scn.is_control, g.decided, g.correct,
                  g.direction, g.kind, fault_masked(scn, plan_for(scn, master_seed, run.fault_profile)), run)
