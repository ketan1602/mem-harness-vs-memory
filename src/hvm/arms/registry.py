"""Arm registry: a new arm adds a factory here, never a branch in the driver."""
from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass

from harness_core.kernel.protocols import Provider

from hvm.arms.base import Arm, SimClock
from hvm.arms.harness_memory import HarnessMemoryArm
from hvm.arms.manual import ManualArm
from hvm.systems.gateway import SoRGateway


@dataclass(frozen=True, slots=True)
class ArmContext:
    gateway: SoRGateway
    clock: SimClock
    seed: str  # per scenario, arm and repeat
    repeat: int
    provider: Provider | None = None
    ttl_days: int = 90  # pre-registered freshness window for the memory arm


def _manual(ctx: ArmContext) -> Arm:
    return ManualArm(ctx.gateway, random.Random(ctx.seed))


def _harness_memory(ctx: ArmContext) -> Arm:
    if ctx.provider is None:
        raise ValueError("arm B+ (Harness + memory) needs a model provider (set the LLM_* variables)")
    return HarnessMemoryArm(ctx.provider, ctx.clock, ctx.gateway, ttl_days=ctx.ttl_days)


ARMS: dict[str, Callable[[ArmContext], Arm]] = {"M": _manual, "B+": _harness_memory}
