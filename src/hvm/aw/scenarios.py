"""The two episodes and their 13 scenarios."""
from __future__ import annotations

from hvm.aw import e1, e2
from hvm.cb.types import Episode, Scenario


def episodes() -> tuple[Episode, ...]:
    return e1.build(), e2.build()


def all_scenarios() -> dict[str, tuple[Episode, Scenario]]:
    return {s.id: (ep, s) for ep in episodes() for s in ep.scenarios}
