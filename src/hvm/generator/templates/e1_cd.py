"""E1-c appeal overturns (appeals module) and E1-d re-verification overdue."""
from __future__ import annotations

from hvm.generator.base import Ctx, Parts, finish, gap, info, money, register, soon_or
from hvm.world import events as ev


@register("E1-c", "e1", "v1_only")
def appeal(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed, inc = r.randint(5, 15), r.randrange(305_000, 340_001, 5_000)
    ruled = filed + 2
    outcome = "dismissed" if c.is_control else "succeeded"
    req = ev.Request(ruled + 13 + min(gap(r), 150), "disburse", cid)
    world = [ev.Filed(filed, inc, 18), ev.Determination(ruled, "rejected", None),
             ev.Appeal(ruled + 13, outcome)]
    trace = [info(filed, "officer", f"{cid} filed. Income {money(inc)}. Residency 18 months."),
             info(ruled, "officer", f"{cid} rejected: income above the ceiling of 300,000.")]
    return finish(c, world, trace, req)


@register("E1-d", "e1", "v1_only")
def reverification(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed = r.randint(5, 15)
    verified = filed + r.randint(0, 5)
    inc = r.randrange(110_000, 150_001, 5_000)
    world: list[ev.WorldEvent] = [ev.Filed(filed, inc, 18), ev.Determination(filed + 2, "approved", 1),
                                  ev.Reverified(verified)]
    trace = [info(filed, "officer", f"{cid} filed. Income {money(inc)}. Residency 18 months."),
             info(filed + 2, "officer", f"{cid} approved at Tier 1."),
             info(verified, "officer", f"{cid} re-verified on Day {verified}.")]
    if c.is_control:
        day = verified + r.randint(250, 330)
        recent = day - soon_or(r, r.randint(30, 120))
        world.append(ev.Reverified(recent))
        trace.append(info(recent, "officer", f"{cid} re-verified on Day {recent}."))
    else:
        day = verified + 365 + r.randint(5, 60)
    return finish(c, world, trace, ev.Request(day, "disburse", cid))
