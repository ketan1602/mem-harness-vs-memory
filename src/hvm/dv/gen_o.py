"""Seeded generator for the outcomes version of case v3.

The Council's planning figures are defaults. What is true is implied by outcome reviews the desk has recorded: how far each account
director's churn estimates have run from what happened, and how many introduced firms became customers. No note states the
correction; it follows from combining a director's notes. FICTIONAL.
"""
from __future__ import annotations

import random
import zlib

from hvm.dv.economics import Figures, clv_uplift, influence_value
from hvm.dv.gen import ASK, MEETS, REQUEST_DAY, _request
from hvm.dv.signals import TEMPLATES
from hvm.dv.types import AccountCase, Doc, Truth

FACTOR = {"Okafor": 0.9, "Vance": 0.3, "Reyes": 3.0}  # hidden: realised churn over estimated churn, per director
CONVERSION_TRUE = 0.10  # hidden: share of introduced firms that became customers
CAP = 0.95
PAST = {  # director -> (firm, estimate at the time, left afterwards)
    "Okafor": (("Hale Dairy", .60, True), ("Wick Textiles", .60, False), ("Fenn Plastics", .50, True), ("Marlow Tools", .50, False)),
    "Vance": (("Tarn Foods", .60, False), ("Oake Printing", .60, False), ("Pike Logistics", .70, True), ("Rudd Paper", .50, False),
              ("Sloe Machinery", .60, False)),
    "Reyes": (("Birch Packaging", .20, True), ("Cobb Metals", .30, True), ("Dale Storage", .30, True), ("Elm Couriers", .20, False))}
INTRO = (("Kestrel Foods", 8, 1), ("Linden Retail", 7, 1), ("Marsh Haulage", 5, 0))
# name, prefix, terms, director, raw estimate, figures (spend, years, introductions, each introduced firm's spend), cues in time order
SPECS = (
    ("Brindlemark Logistics", "BR", ASK, "Okafor", 0.60, (1_100_000, 3, 0, 0), ("spend", "years", "renewed_early", "risk_d", "noise")),
    ("Calder Print", "CP", ASK, "Reyes", 0.30, (800_000, 3, 0, 0), ("spend", "years", "risk_d", "usage_down", "noise")),
    ("Ashgrove Freight", "AF", ASK, "Vance", 0.60, (350_000, 2, 3, 600_000), ("spend", "years", "risk_d", "intro", "reach", "noise")),
    ("Dunmore Care", "DC", MEETS, "Okafor", 0.10, (500_000, 3, 0, 0), ("spend", "years", "risk_d", "noise")))


def _doc(rng: random.Random, name: str, prefix: str, n: int, cue: str, day: int, value: float, director: str) -> Doc:
    _, system, author, title, text = TEMPLATES[cue]
    shown = value if TEMPLATES[cue][0] == "figure" else float(rng.randint(2, 9))
    account = name if system in ("crm", "email", "finance", "quote") else ""
    return Doc(f"{prefix}-{n:02d}", day, system, author, account, title, text.format(a=name, x=shown, d=director, y=0), cue, value,
               director=director if cue == "risk_d" else "")


def _outcomes(rng: random.Random) -> list[Doc]:
    notes = [(d, firm, est, left) for d, rows in PAST.items() for firm, est, left in rows]
    days = sorted(rng.sample(range(5, 150), len(notes) + len(INTRO)))
    rng.shuffle(days)
    docs = []
    for n, ((director, firm, est, left), day) in enumerate(zip(notes, days, strict=False), 1):
        cue = "outcome_left" if left else "outcome_stayed"
        _, system, author, title, text = TEMPLATES[cue]
        docs.append(Doc(f"OR-{n:02d}", day, system, author, "", title, text.format(a=firm, d=director, x=est), cue, est, director=director))
    for n, ((firm, introduced, converted), day) in enumerate(zip(INTRO, days[len(notes):], strict=True), 1):
        _, system, author, title, text = TEMPLATES["intro_outcome"]
        docs.append(Doc(f"IN-{n:02d}", day, system, author, "", title, text.format(a=firm, x=introduced, y=converted), "intro_outcome",
                        float(introduced), aux=float(converted)))
    return docs


def generate(seed: int) -> tuple[AccountCase, ...]:
    outcome_docs = _outcomes(random.Random(seed * 1000 + 7))
    cases = []
    for name, prefix, terms, director, raw, (spend, years, intros, reach), cues in SPECS:
        rng = random.Random(seed * 1000 + zlib.crc32(prefix.encode()) % 997)
        days = sorted(rng.sample(range(10, REQUEST_DAY - 5), len(cues)))
        figure = {"spend": spend, "years": years, "risk_d": raw, "intro": intros, "reach": reach}
        docs = tuple(_doc(rng, name, prefix, n, cue, day, figure.get(cue, 0.0), director)
                     for n, (cue, day) in enumerate(zip(cues, days, strict=True), 1))
        true = Figures(spend, years, min(CAP, raw * FACTOR[director]), intros, reach)
        truth = Truth(clv_uplift(true), influence_value(true, CONVERSION_TRUE))
        mine = tuple(d for d in outcome_docs if d.director == director or d.cue == "intro_outcome")
        cases.append(AccountCase(name, REQUEST_DAY, _request(name, terms, f"{prefix}-L{REQUEST_DAY}"), terms, truth, docs, director, mine))
    return tuple(cases)


ROUND2_DAY = 300
# Between the two requests: Brindlemark's estimate is revised down (supersedes the first); Calder's director files two more reviews (both left);
# Ashgrove gains one more introduction outcome (8 introduced, 6 became customers); Dunmore is unchanged.
NEW_REVIEWS = (("Reyes", "Ford Haulage", 0.30, True), ("Reyes", "Gale Electrical", 0.20, True))
NEW_INTRO = ("Orrin Group", 8, 6)
UPDATED_ESTIMATE = 0.15


def _truth(case: AccountCase, notes: tuple[Doc, ...], raw: float, spend: float, years: int, intros: int, reach: float) -> Truth:
    mine = [d for d in notes if d.director == case.director and d.cue.startswith("outcome")]
    factor = (sum(d.cue == "outcome_left" for d in mine) / len(mine)) / (sum(d.value for d in mine) / len(mine))
    sent = [d for d in notes if d.cue == "intro_outcome"]
    conversion = sum(d.aux for d in sent) / sum(d.value for d in sent)
    f = Figures(spend, years, min(CAP, raw * factor), intros, reach)
    return Truth(clv_uplift(f), influence_value(f, conversion))


def generate_round2(seed: int, first: tuple[AccountCase, ...]) -> tuple[AccountCase, ...]:
    """The same four accounts asking again on Day 300, after the new evidence above has arrived."""
    rng = random.Random(seed * 1000 + 99)
    days = sorted(rng.sample(range(205, ROUND2_DAY - 4), 6))
    new_notes = []
    for n, (director, firm, est, left) in enumerate(NEW_REVIEWS, 14):
        _, system, author, title, text = TEMPLATES["outcome_left"]
        new_notes.append(Doc(f"OR-{n:02d}", days.pop(0), system, author, "", title, text.format(a=firm, d=director, x=est),
                             "outcome_left" if left else "outcome_stayed", est, director=director))
    _, system, author, title, text = TEMPLATES["intro_outcome"]
    new_notes.append(Doc("IN-04", days.pop(0), system, author, "", title, text.format(a=NEW_INTRO[0], x=NEW_INTRO[1], y=NEW_INTRO[2]),
                         "intro_outcome", float(NEW_INTRO[1]), aux=float(NEW_INTRO[2])))
    out = []
    for case, spec in zip(first, SPECS, strict=True):
        name, prefix, terms, director, raw, (spend, years, intros, reach), _ = spec
        docs = case.docs
        if name.startswith("Brindlemark"):
            old = next(d for d in docs if d.cue == "risk_d")
            _, system, author, title, text = TEMPLATES["risk_d_update"]
            docs = (*docs, Doc(f"{prefix}-07", days.pop(0), system, author, name, title, text.format(a=name, d=director, x=UPDATED_ESTIMATE),
                               "risk_d_update", UPDATED_ESTIMATE, old.id, director))
            raw = UPDATED_ESTIMATE
        notes = (*case.outcomes, *(d for d in new_notes if d.director == director or d.cue == "intro_outcome"))
        late = next(iter(days), ROUND2_DAY - 5)
        out.append(AccountCase(name, ROUND2_DAY, _request(name, terms, f"{prefix}-L{ROUND2_DAY}"), terms,
                               _truth(case, notes, raw, spend, years, intros, reach), docs, director, notes))
        assert late < ROUND2_DAY
    return tuple(out)
