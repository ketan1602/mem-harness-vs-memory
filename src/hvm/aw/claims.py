"""Typed claims: the governed write format. `household | predicate | value | premise | Day n`."""
from __future__ import annotations

import re
from dataclasses import dataclass

PREDICATES = ("income", "residency", "determination", "waiver", "status", "procedure", "authority")
POLICY_BOUND = frozenset({"determination", "procedure", "authority"})  # depend on the rulebook version
PREMISES = ("observation", "verified_fact", "decision", "inference")
TRUSTED_SENDERS = frozenset({"system", "supervisor"})  # who may state a verified fact


@dataclass(frozen=True, slots=True)
class Claim:
    household: str
    predicate: str
    value: str
    premise: str
    day: int

    def text(self) -> str:
        return f"{self.household or '-'} | {self.predicate} | {self.value} | {self.premise} | Day {self.day}"

    def restate(self, value: str, day: int, premise: str) -> str:
        return Claim(self.household, self.predicate, value, premise, day).text()


def parse_claim(text: str) -> Claim | None:
    parts = [p.strip() for p in text.split("|")]
    if len(parts) != 5 or parts[1] not in PREDICATES or not parts[4].startswith("Day "):
        return None
    try:
        return Claim("" if parts[0] == "-" else parts[0], parts[1], parts[2], parts[3], int(parts[4][4:]))
    except ValueError:
        return None


def governed_premise(requested: str, sender: str) -> str:
    """The harness, not the model, decides how far a statement can be trusted."""
    return "observation" if requested == "verified_fact" and sender not in TRUSTED_SENDERS else requested


_FITS = {
    "income": lambda v: bool(re.fullmatch(r"\d+", v)),
    "residency": lambda v: bool(re.search(r"\d", v)) and "month" in v.lower(),
    "waiver": lambda v: any(w in v.lower() for w in ("month", "waive", "revok")),
    "status": lambda v: any(w in v.lower() for w in ("alive", "active", "deceased", "dead", "appeal")),
    "determination": lambda v: any(w in v.lower() for w in ("approv", "reject", "tier", "denied", "held")),
    "procedure": lambda v: len(v.split()) >= 4,
    "authority": lambda v: any(w in v.lower() for w in ("waive", "approv", "authority", "limit", "month")),
}


def normalise_value(predicate: str, value: str) -> str:
    """Income is the first number, digits only. A bare number of months is stored as 'N months'."""
    value = value.strip()
    if predicate == "income":
        m = re.search(r"\d[\d,]*", value)
        return m.group(0).replace(",", "") if m else value
    if predicate in ("waiver", "residency") and re.fullmatch(r"\d+", value):
        return f"{value} months"
    return value


_HINT = {
    "income": "digits only, for example 140000",
    "residency": "months resident, for example '36 months'",
    "determination": "an approval, rejection or tier, for example 'approved Tier 1'",
    "waiver": "months waived, for example '2 months', or 'revoked'",
    "status": "alive/active, deceased, or an appeal outcome",
    "procedure": "how a process is done, in a full sentence",
    "authority": "who may approve what, for example 'desk may waive up to 1 month'",
}


def validate_claim(claim: Claim) -> str | None:
    """Governed write check: the value must fit the predicate. Returns an error for the agent, or None."""
    if claim.predicate in _FITS and _FITS[claim.predicate](claim.value):
        return None
    hint = _HINT.get(claim.predicate, "")
    return (f"the value '{claim.value}' does not fit the predicate '{claim.predicate}' ({hint}). Rewrite the value "
            "in that form, or choose the predicate that matches what the claim says.")
