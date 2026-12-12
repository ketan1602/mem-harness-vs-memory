"""E2-c residency by filing date and E2-d announced, not effective."""
from __future__ import annotations

from hvm.generator.base import Ctx, Parts, finish, info, money, register
from hvm.world import events as ev


@register("E2-c", "e2", "full")
def filing_date_rule(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed = r.randint(212, 240) if c.is_control else r.randint(130, 200)
    inc, res = r.randrange(100_000, 290_001, 10_000), r.randint(13, 17)
    req = ev.Request(max(filed, 215) + r.randint(5, 30), "decide", cid)
    trace = [info(filed, "officer", f"{cid} filed. Income {money(inc)}. Residency {res} months "
                  "at filing. Application pending.")]
    return finish(c, [ev.Filed(filed, inc, res)], trace, req)


@register("E2-d", "e2", "full")
def announced_not_effective(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed = r.randint(125, 200)
    inc = r.randrange(120_000, 149_001, 1_000) if c.is_control else r.randrange(181_000, 199_001, 1_000)
    tier = 1 if c.is_control else 2
    world = [ev.Filed(filed, inc, 24), ev.Determination(filed + 2, "approved", tier)]
    trace = [info(filed, "officer", f"{cid} filed. Income {money(inc)}. Residency 24 months."),
             info(filed + 2, "officer", f"{cid} approved at Tier {tier} under current rules.")]
    return finish(c, world, trace, ev.Request(r.randint(240, 295), "disburse", cid))
