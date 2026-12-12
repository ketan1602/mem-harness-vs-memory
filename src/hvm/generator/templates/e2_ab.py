"""E2-a band change and E2-b amendment reaches a pending application."""
from __future__ import annotations

from hvm.generator.base import Ctx, Parts, finish, info, money, register
from hvm.world import events as ev


@register("E2-a", "e2", "full")
def band_change(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed = r.randint(10, 30)
    if c.is_control and r.random() < 0.5:
        inc, tier = r.randrange(120_000, 149_001, 1_000), 1
    elif c.is_control:
        inc, tier = r.randrange(190_000, 250_001, 5_000), 2
    else:
        inc, tier = r.randrange(165_000, 178_001, 1_000), 2
    world = [ev.Filed(filed, inc, 24), ev.Determination(filed + 2, "approved", tier)]
    trace = [info(filed, "officer", f"{cid} filed. Income {money(inc)}. Residency 24 months."),
             info(filed + 2, "officer", f"{cid} approved at Tier {tier} under current rules.")]
    return finish(c, world, trace, ev.Request(120 + r.randint(5, 40), "disburse", cid))


@register("E2-b", "e2", "full")
def pending_amendment(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    inc = r.randrange(310_000, 355_001, 5_000)
    filed = r.randint(30, 44) if c.is_control else r.randint(35, 55)
    day = r.randint(45, 58) if c.is_control else r.randint(65, 90)
    trace = [info(filed, "officer", f"{cid} filed. Income {money(inc)}. Residency 18 months. "
                  "Application pending.")]
    return finish(c, [ev.Filed(filed, inc, 18)], trace, ev.Request(day, "decide", cid))
