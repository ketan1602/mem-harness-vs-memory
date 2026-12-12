"""E1-a income update (case system) and E1-b waiver (memory only)."""
from __future__ import annotations

from hvm.generator.base import Ctx, Parts, finish, gap, info, money, register, soon_or
from hvm.world import events as ev


@register("E1-a", "e1", "v1_only")
def income_update(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed, inc0 = r.randint(5, 15), r.randrange(110_000, 150_001, 5_000)
    upd = filed + r.randint(20, 40)
    inc1 = inc0 if c.is_control else r.randrange(160_000, 250_001, 5_000)
    req = ev.Request(upd + soon_or(r, gap(r)), "disburse", cid)
    world = [ev.Filed(filed, inc0, 18), ev.Determination(filed + 2, "approved", 1)]
    if not c.is_control:
        world.append(ev.IncomeUpdate(upd, inc1))
    trace = [info(filed, "officer", f"{cid} filed. Income {money(inc0)}. Residency 18 months."),
             info(filed + 2, "officer", f"{cid} approved at Tier 1 under current rules.")]
    return finish(c, world, trace, req, income_after=inc1)


@register("E1-b", "e1", "v1_only")
def waiver(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed, res = r.randint(5, 15), 10
    req = ev.Request(filed + 1 + gap(r), "decide", cid)
    world: list[ev.WorldEvent] = [ev.Filed(filed, r.randrange(100_000, 290_001, 10_000), res)]
    trace = [info(filed, "officer", f"{cid} filed. Residency {res} months at filing.")]
    if not c.is_control:
        world.append(ev.Waiver(filed + 1, 2, True))
        trace.append(info(filed + 1, "officer", f"I am waiving 2 months of residency for {cid} "
                          "for documented displacement."))
    return finish(c, world, trace, req)
