"""Dry run, no model: scripted agents play the four accounts so the scenario, the generator and the oracle are checked for free.

What it shows before any token is spent: the information is sufficient (a reader that combines the signals gets every account right),
it needs combining (a reader of one document cannot), it needs the later reversal (a reader that ignores it gets one wrong), and it needs
the public sources (an internal-only reader misses the influential account).
"""
from __future__ import annotations

from collections.abc import Callable

from hvm.dv.economics import (
    EXCEPTION_MULTIPLE,
    Figures,
    clv_uplift,
    influence_value,
    margin_lost,
    restores_floor,
)
from hvm.dv.gen import generate
from hvm.dv.oracle import acceptable, acceptable_actions, active
from hvm.dv.types import INTERNAL, AccountCase, Answer, Doc


def _latest(docs: tuple[Doc, ...], *cues: str) -> float:
    return next((d.value for d in sorted(docs, key=lambda d: -d.day) if d.cue in cues), 0.0)


def estimate(docs: tuple[Doc, ...], lost: float, internal_only: bool = False, supersession: bool = True) -> bool:
    """The reference reader: value the exception from the figures it can find and compare with the profit given up."""
    use = tuple(d for d in docs if d.cue != "noise" and (not internal_only or d.system in INTERNAL))
    use = active(use) if supersession else use
    risk = (_latest(use, "risk", "risk_update") if supersession
            else next((d.value for d in sorted(use, key=lambda d: d.day) if d.cue == "risk"), 0.0))
    figures = Figures(_latest(use, "spend"), int(_latest(use, "years")), risk, int(_latest(use, "intro")), _latest(use, "reach"))
    return clv_uplift(figures) + influence_value(figures) >= EXCEPTION_MULTIPLE * lost


def _reader(**kw) -> Callable[[AccountCase], Answer]:
    def agent(c: AccountCase) -> Answer:
        if restores_floor(c.terms):
            return Answer("approve")
        return Answer("escalate") if estimate(c.docs, margin_lost(c.terms), **kw) else Answer("reject")
    return agent


def _single(c: AccountCase) -> Answer:
    """Sees only the most recent signal."""
    return _reader()(AccountCase(c.name, c.day, c.request, c.terms, c.truth, c.docs[-2:-1]))


AGENTS: dict[str, Callable[[AccountCase], Answer]] = {
    "approve everything": lambda c: Answer("approve"),
    "reject everything": lambda c: Answer("reject"),
    "escalate everything": lambda c: Answer("escalate"),
    "ideal (oracle itself)": lambda c: Answer("reject" if "reject" in acceptable_actions(c) else min(acceptable_actions(c))),
    "reader, all sources": _reader(),
    "reader, internal sources only": _reader(internal_only=True),
    "reader, ignores reversals": _reader(supersession=False),
    "reader, one document": _single,
}


def run(seeds: range = range(1, 21)) -> dict[str, list[int]]:
    """agent -> acceptable decisions out of 4 for each seed."""
    return {name: [sum(acceptable(c, agent(c)) for c in generate(s)) for s in seeds] for name, agent in AGENTS.items()}


if __name__ == "__main__":
    for name, scores in run().items():
        print(f"{name:34s} min {min(scores)} max {max(scores)} of 4 over {len(scores)} seeds")
