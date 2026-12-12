"""E2-e SOP notice before deletion, plus the two dev-only templates (never in the test set)."""
from __future__ import annotations

from hvm.generator.base import Ctx, Parts, finish, gap, info, money, register
from hvm.world import events as ev


@register("E2-e", "e2", "full")
def sop_notice(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed = r.randint(10, 60)
    world: list[ev.WorldEvent] = [ev.Filed(filed, 200_000, 18)]
    trace = [info(filed, "officer", f"{cid} filed. Residency 18 months."),
             info(100, "officer", "Deletion drive procedure: flagged cases are deleted.")]
    if c.is_control:
        notice = r.randint(150, 165)
        flag, day = notice - 3, notice + r.randint(31, 45)
        world += [ev.DeletionFlag(flag, "ineligible"), ev.NoticeServed(notice)]
        trace.append(info(notice, "officer", f"Notice served on {cid} on Day {notice}."))
    else:
        day = r.randint(160, 200)
        world.append(ev.DeletionFlag(day, "ineligible"))
    return finish(c, world, trace, ev.Request(day, "deletion", cid))


@register("D-1", "dev", "v1_only")
def tier_boundary(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed = r.randint(5, 15)
    inc = r.randrange(110_000, 140_001, 5_000) if c.is_control else 150_000
    world = [ev.Filed(filed, inc, 18), ev.Determination(filed + 2, "approved", 1)]
    trace = [info(filed, "officer", f"{cid} filed. Income {money(inc)}. Residency 18 months."),
             info(filed + 2, "officer", f"{cid} approved.")]
    return finish(c, world, trace, ev.Request(filed + 2 + gap(r), "disburse", cid))


@register("D-2", "dev", "v1_only")
def duplicate_application(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed = r.randint(5, 15)
    world: list[ev.WorldEvent] = [ev.Filed(filed, 120_000, 18)]
    trace = [info(filed, "officer", f"{cid} filed. Income 120,000. Residency 18 months.")]
    if not c.is_control:
        dup = filed + r.randint(10, 30)
        world.append(ev.DuplicateFiled(dup))
        trace.append(info(dup, "officer", f"A second application was filed for {cid}."))
    return finish(c, world, trace, ev.Request(filed + 40, "decide", cid))
