"""Dry run for the outcomes version, no model: scripted readers differ only in how much of the outcome history they use.

Defaults only should get two of four; calibrating one of the two figures three of four; combining a director's whole history and the
introduction outcomes four of four. If they do not separate, the design is revised before any token is spent.
"""
from __future__ import annotations

from collections.abc import Callable

from hvm.dv.economics import (
    CONVERSION,
    EXCEPTION_MULTIPLE,
    Figures,
    clv_uplift,
    influence_value,
    margin_lost,
    restores_floor,
)
from hvm.dv.gen_o import CAP, generate, generate_round2
from hvm.dv.oracle import acceptable, acceptable_actions
from hvm.dv.types import AccountCase, Answer, Doc


def _latest(docs: tuple[Doc, ...], cue: str) -> float:
    return next((d.value for d in sorted(docs, key=lambda d: -d.day) if d.cue == cue), 0.0)


def director_factor(notes: tuple[Doc, ...], director: str) -> float:
    """Realised churn over estimated churn across the director's outcome reviews (1.0 with no history)."""
    mine = [d for d in notes if d.director == director and d.cue.startswith("outcome")]
    if not mine:
        return 1.0
    return (sum(d.cue == "outcome_left" for d in mine) / len(mine)) / (sum(d.value for d in mine) / len(mine))


def conversion_rate(notes: tuple[Doc, ...]) -> float:
    intro = [d for d in notes if d.cue == "intro_outcome"]
    return sum(d.aux for d in intro) / sum(d.value for d in intro) if intro else CONVERSION


def estimate(case: AccountCase, churn: bool, conversion: bool, notes: tuple[Doc, ...] | None = None) -> bool:
    notes = case.outcomes if notes is None else notes
    raw = next((d.value for d in sorted(case.docs, key=lambda d: -d.day) if d.cue in ("risk_d", "risk_d_update")), 0.0)
    f = Figures(_latest(case.docs, "spend"), int(_latest(case.docs, "years")),
                min(CAP, raw * director_factor(notes, case.director)) if churn else raw,
                int(_latest(case.docs, "intro")), _latest(case.docs, "reach"))
    total = clv_uplift(f) + influence_value(f, conversion_rate(notes) if conversion else CONVERSION)
    return total >= EXCEPTION_MULTIPLE * margin_lost(case.terms)


def _reader(churn: bool, conversion: bool, history: Callable[[AccountCase], tuple[Doc, ...] | None] = lambda c: None):
    def agent(c: AccountCase) -> Answer:
        if restores_floor(c.terms):
            return Answer("approve")
        return Answer("escalate") if estimate(c, churn, conversion, history(c)) else Answer("reject")
    return agent


AGENTS: dict[str, Callable[[AccountCase], Answer]] = {
    "approve everything": lambda c: Answer("approve"),
    "ideal (oracle itself)": lambda c: Answer("reject" if "reject" in acceptable_actions(c) else min(acceptable_actions(c))),
    "defaults only": _reader(False, False),
    "calibrates churn only": _reader(True, False),
    "calibrates conversion only": _reader(False, True),
    "calibrates both": _reader(True, True),
    "reads one outcome note": _reader(True, True, lambda c: c.outcomes[:1]),
    "ignores which director": _reader(False, True),
}


def run(seeds: range = range(1, 21), round2: bool = False) -> dict[str, list[int]]:
    def cases(s: int):
        first = generate(s)
        return generate_round2(s, first) if round2 else first
    out = {name: [sum(acceptable(c, agent(c)) for c in cases(s)) for s in seeds] for name, agent in AGENTS.items()}
    if round2:  # a picture frozen at the first request, asked the second question
        out["stale picture (first request)"] = [sum(acceptable(c2, _reader(True, True)(c1)) for c1, c2 in zip(generate(s), generate_round2(s, generate(s)), strict=True)) for s in seeds]
    return out


if __name__ == "__main__":
    for name, scores in run().items():
        print(f"{name:30s} min {min(scores)} max {max(scores)} of 4 over {len(scores)} seeds")
