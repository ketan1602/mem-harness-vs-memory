"""The arm interface, the decision record, and the simulated clock."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

from hvm.world.events import Message, Request

EPOCH = datetime(2026, 1, 1, tzinfo=UTC)


class SimClock:
    """Simulated clock; each read ticks one microsecond so same-day writes order deterministically."""

    def __init__(self) -> None:
        self._days, self._ticks = 0, 0

    def __call__(self) -> datetime:
        self._ticks += 1
        return EPOCH + timedelta(days=self._days, microseconds=self._ticks)

    @property
    def day(self) -> int:
        return self._days

    def advance_to(self, day: int) -> None:
        if day < self._days:
            raise ValueError(f"cannot move the clock backwards ({self._days} -> {day})")
        self._days = day


@dataclass(frozen=True, slots=True)
class Decision:
    action: str
    tier: int | None = None
    parse_failed: bool = False
    tokens: int = 0
    premises: tuple[str, ...] = ()
    recalled: tuple[str, ...] = ()
    unsupported: bool = False
    traceable: bool = True
    premise_days: tuple[int, ...] = ()
    steps: int = 0
    tools: tuple[str, ...] = ()


class Arm(Protocol):
    name: str

    def observe(self, msg: Message) -> None: ...
    def decide(self, request: Request, message: Message) -> Decision: ...
