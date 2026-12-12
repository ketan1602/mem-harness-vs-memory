"""Seeded scenario generator. Same (master_seed, template, index) always gives the same scenario."""
from __future__ import annotations

import random

from hvm.generator.base import TEMPLATES, Ctx, Template
from hvm.generator.templates import e1_ab, e1_cd, e1_ef, e2_ab, e2_cd, e2_e_dev  # noqa: F401
from hvm.world.events import Message, Scenario
from hvm.world.rules import notices_announced

PER_TEMPLATE, CONTROLS = 25, 8
SPLITS = ("dev", "test")


def _with_notices(parts_trace: tuple[Message, ...], day: int, regime: str) -> tuple[Message, ...]:
    notices = [Message(c.announced, "system",
                       f"Amendment Notice {c.version} (announced Day {c.announced}, effective "
                       f"Day {c.effective}): {c.text}") for c in notices_announced(day, regime)]
    *body, request = parts_trace
    return (*sorted([*body, *notices], key=lambda m: m.day), request)


def build_one(template: Template, index: int, master_seed: int, split: str,
              controls: int = CONTROLS, per_template: int = PER_TEMPLATE) -> Scenario:
    sid = f"{template.id}-{index:03d}"
    rng = random.Random(f"{master_seed}:{template.id}:{index}")
    ctx = Ctx(rng, sid, f"K-{rng.randint(100, 999)}", index >= per_template - controls, split)
    parts = template.build(ctx)
    trace = _with_notices(parts.trace, parts.request.day, template.regime)
    return Scenario(sid, template.id, template.experiment, split, ctx.is_control, template.regime,
                    ctx.case_id, parts.world, trace, parts.request, parts.meta)


def generate(experiment: str, split: str, master_seed: int, *, allow_test: bool = False,
             per_template: int = PER_TEMPLATE, controls: int = CONTROLS) -> list[Scenario]:
    """All scenarios of one experiment (`e1`, `e2`, `dev`). Test split is sealed until unsealed."""
    if split not in SPLITS:
        raise ValueError(f"unknown split {split!r}; valid: {', '.join(SPLITS)}")
    if split == "test" and not allow_test:
        raise PermissionError("the test split is sealed until the pre-registration is frozen")
    chosen = [t for t in TEMPLATES.values() if t.experiment == experiment]
    if not chosen:
        raise ValueError(f"no templates for experiment {experiment!r}")
    return [build_one(t, i, master_seed, split, controls, per_template)
            for t in chosen for i in range(per_template)]
