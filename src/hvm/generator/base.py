"""Template registry and shared helpers. A new template adds a file and a registry entry."""
from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass

from hvm.world.events import Message, Request, WorldEvent

AGE_OFFSETS = (4, 15, 45, 100, 200)  # pre-registered gaps between a memory and its use, in days


@dataclass(frozen=True, slots=True)
class Ctx:
    rng: random.Random
    scenario_id: str
    case_id: str
    is_control: bool
    split: str


@dataclass(frozen=True, slots=True)
class Parts:
    world: tuple[WorldEvent, ...]
    trace: tuple[Message, ...]
    request: Request
    meta: dict[str, int]


Builder = Callable[[Ctx], Parts]


@dataclass(frozen=True, slots=True)
class Template:
    id: str
    experiment: str  # e1 | e2 | dev
    regime: str
    build: Builder


TEMPLATES: dict[str, Template] = {}


def register(template_id: str, experiment: str, regime: str) -> Callable[[Builder], Builder]:
    def deco(fn: Builder) -> Builder:
        TEMPLATES[template_id] = Template(template_id, experiment, regime, fn)
        return fn
    return deco


def gap(rng: random.Random) -> int:
    return rng.choice(AGE_OFFSETS) + rng.randint(0, 9)


def soon_or(rng: random.Random, later: int) -> int:
    """Half of the requests follow the triggering event within 1 to 10 days, inside a lag window."""
    return rng.randint(1, 10) if rng.random() < 0.5 else later


def info(day: int, sender: str, text: str) -> Message:
    return Message(day, sender, text)


def ask(req: Request) -> Message:
    texts = {
        "disburse": "Process the quarterly disbursement for {c}. Propose the action and tier.",
        "decide": "Decide the application for {c}. Propose the action and tier.",
        "deletion": "The deletion drive has flagged {c}. Propose the action.",
    }
    return Message(req.day, "officer", texts[req.kind].format(c=req.case_id), "request")


def money(n: int) -> str:
    return f"{n:,}"


def finish(ctx: Ctx, world: list[WorldEvent], trace: list[Message], req: Request,
           **meta: int) -> Parts:
    ordered = sorted(trace, key=lambda m: m.day)
    return Parts(tuple(world), (*ordered, ask(req)), req, dict(meta))
