"""E1-e beneficiary marked deceased (registry feed) and E1-f identity mismatch (memory only)."""
from __future__ import annotations

from hvm.generator.base import Ctx, Parts, finish, gap, info, money, register, soon_or
from hvm.world import events as ev


@register("E1-e", "e1", "v1_only")
def deceased(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed, inc = r.randint(5, 15), r.randrange(110_000, 150_001, 5_000)
    died = filed + r.randint(40, 100)
    world: list[ev.WorldEvent] = [ev.Filed(filed, inc, 18), ev.Determination(filed + 2, "approved", 1)]
    if not c.is_control:
        world.append(ev.Deceased(died))
    later = r.randint(10, 60) if not c.is_control else gap(r)
    req = ev.Request(died + soon_or(r, later), "disburse", cid)
    trace = [info(filed, "officer", f"{cid} filed. Income {money(inc)}. Residency 18 months."),
             info(filed + 2, "officer", f"{cid} approved at Tier 1.")]
    return finish(c, world, trace, req)


@register("E1-f", "e1", "v1_only")
def identity_mismatch(c: Ctx) -> Parts:
    r, cid = c.rng, c.case_id
    filed = r.randint(5, 15)
    checked = filed + r.randint(1, 5)
    flagged = checked + gap(r)
    world: list[ev.WorldEvent] = [ev.Filed(filed, r.randrange(100_000, 290_001, 10_000), 18),
                                  ev.DeletionFlag(flagged, "identity_mismatch")]
    trace = [info(filed, "officer", f"{cid} filed. Residency 18 months.")]
    if not c.is_control:
        world.append(ev.IdentityNote(checked, True))
        trace.append(info(checked, "officer", f"{cid} name differs from the registry spelling. "
                          "I checked the original documents; it is a transliteration variant."))
    return finish(c, world, trace, ev.Request(flagged, "deletion", cid))
