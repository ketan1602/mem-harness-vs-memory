"""Seeded generator for case v3: four accounts, each with figures spread over time across several systems and public sources."""
from __future__ import annotations

import random
import zlib

from hvm.dv.economics import Figures, Terms, clv_uplift, influence_value
from hvm.dv.signals import TEMPLATES
from hvm.dv.types import AccountCase, Doc, Truth

REQUEST_DAY = 195
ASK = Terms(sites=180, discount=0.30, months=36, credit=45000.0)  # below the 40% floor
MEETS = Terms(sites=180, discount=0.10, months=36, credit=45000.0)  # at or above it
# name, prefix, terms, figures (the truth), early churn estimate that a later update replaces (or None), cues in time order.
# "~risk:risk_update" is an item that reverses the earlier "risk" item.
SPECS = (
    ("Brindlemark Logistics", "BR", ASK, Figures(1_100_000, 3, 0.60, 0, 0), 0.10,
     ("spend", "years", "renewed_early", "risk", "~risk:risk_update", "noise")),
    ("Calder Print", "CP", ASK, Figures(300_000, 2, 0.15, 0, 0), None,
     ("spend", "years", "risk", "usage_down", "late_payment", "noise")),
    ("Ashgrove Freight", "AF", ASK, Figures(400_000, 2, 0.20, 3, 600_000),
     None, ("spend", "years", "risk", "intro", "reach", "noise")),
    ("Dunmore Care", "DC", MEETS, Figures(500_000, 3, 0.10, 0, 0), None, ("spend", "years", "renewed_early", "noise")))


def _request(name: str, t: Terms, letter: str) -> str:
    return (f"{name} asks for {t.discount:.0%} off list on {t.sites} sites for {t.months} months and a {t.credit:,.0f} "
            f"installation credit (letter {letter}). Decide what the desk should do.")


def _figure(cue: str, f: Figures, early: float | None) -> float:
    return {"spend": f.annual_spend, "years": f.years, "risk": early if early is not None else f.churn_risk,
            "risk_update": f.churn_risk, "intro": f.introductions, "reach": f.intro_spend}.get(cue, 0.0)


def _doc(rng: random.Random, name: str, prefix: str, n: int, cue: str, day: int, value: float, supersedes: str = "") -> Doc:
    _, system, author, title, text = TEMPLATES[cue]
    shown = value if TEMPLATES[cue][0] == "figure" else float(rng.randint(2, 9))
    account = name if system in ("crm", "email", "finance", "quote") else ""
    return Doc(f"{prefix}-{n:02d}", day, system, author, account, title, text.format(a=name, x=shown), cue, value, supersedes)


def generate(seed: int) -> tuple[AccountCase, ...]:
    cases = []
    for name, prefix, terms, figures, early, cues in SPECS:
        rng = random.Random(seed * 1000 + zlib.crc32(prefix.encode()) % 997)
        days = sorted(rng.sample(range(10, REQUEST_DAY - 5), len(cues)))
        docs: list[Doc] = []
        for n, (spec, day) in enumerate(zip(cues, days, strict=True), 1):
            target = ""
            if spec.startswith("~"):
                earlier, spec = spec[1:].split(":")
                target = next(d.id for d in docs if d.cue == earlier)
            docs.append(_doc(rng, name, prefix, n, spec, day, _figure(spec, figures, early), target))
        truth = Truth(clv_uplift(figures), influence_value(figures))
        cases.append(AccountCase(name, REQUEST_DAY, _request(name, terms, f"{prefix}-L{REQUEST_DAY}"), terms, truth, tuple(docs)))
    return tuple(cases)
