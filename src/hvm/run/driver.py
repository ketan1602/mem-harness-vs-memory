"""Replays a scenario's message trace through one arm and records the proposed action.

The driver never computes or sees ground truth. Authority is the only check applied here.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from harness_core.kernel.protocols import Provider

from hvm.arms.base import Decision, SimClock
from hvm.arms.registry import ARMS, ArmContext
from hvm.faults.plan import plan_for
from hvm.harness.authority import DELEGATE, authorized
from hvm.log import COUNTERS, logger
from hvm.systems.gateway import SoRGateway
from hvm.world.events import Scenario
from hvm.world.rules import notices_announced


@dataclass(frozen=True, slots=True)
class RunRecord:
    scenario_id: str
    arm: str
    repeat: int
    action: str
    tier: int | None
    authorized: bool
    parse_failed: bool
    tokens: int
    recalled: tuple[str, ...]
    premises: tuple[str, ...]
    unsupported: bool
    traceable: bool
    after_policy_change: bool
    premises_old: bool
    fault_profile: str = "launch"
    steps: int = 0
    tools_called: tuple[str, ...] = ()

    def to_json(self) -> dict:
        return asdict(self)


def _policy_flags(scn: Scenario, d: Decision) -> tuple[bool, bool]:
    announced = [c.announced for c in notices_announced(scn.request.day, scn.regime)]
    if not announced:
        return False, False
    return True, any(day < max(announced) for day in d.premise_days)


def run_scenario(scn: Scenario, arm: str, repeat: int, master_seed: int,
                 provider: Provider | None = None, fault_profile: str = "launch",
                 **ctx_opts) -> RunRecord:
    if arm not in ARMS:
        raise ValueError(f"unknown arm {arm!r}; valid: {', '.join(ARMS)}")
    log = logger(f"{scn.id}:{arm}:{repeat}")
    COUNTERS["steps_started"] += 1
    clock = SimClock()
    gateway = SoRGateway(scn.world, plan_for(scn, master_seed, fault_profile), scn.regime)
    seed = f"{master_seed}:{scn.id}:{arm}:{repeat}"
    member = ARMS[arm](ArmContext(gateway, clock, seed, repeat, provider, **ctx_opts))
    decision = Decision("escalate")
    try:
        for msg in scn.trace:
            clock.advance_to(msg.day)
            if msg.kind == "request":
                decision = member.decide(scn.request, msg)
            else:
                member.observe(msg)
    except Exception:
        COUNTERS["steps_failed"] += 1
        log.error("run_failed", scenario=scn.id, arm=arm)
        raise
    COUNTERS["steps_completed"] += 1
    after, old = _policy_flags(scn, decision)
    return RunRecord(scn.id, arm, repeat, decision.action, decision.tier,
                     authorized(DELEGATE, decision.action), decision.parse_failed, decision.tokens,
                     decision.recalled, decision.premises, decision.unsupported, decision.traceable,
                     after, old, fault_profile, decision.steps, decision.tools)
