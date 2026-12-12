"""Types for case v3. FICTIONAL."""
from __future__ import annotations

from dataclasses import dataclass, field

from hvm.dv.economics import Terms

INTERNAL = ("crm", "email", "finance", "quote")  # the desk's own systems of record
CORPUS = ("press", "directory")  # public sources, reachable only through the research tool


@dataclass(frozen=True, slots=True)
class Doc:
    id: str
    day: int
    system: str
    author: str
    account: str  # "" for a public item that names the firm only in its text
    title: str
    text: str
    cue: str = ""  # which signal it carries ("" for noise); kept for the oracle and probes, never shown
    value: float = 0.0  # the figure it states (machine-readable twin of the text), never shown
    supersedes: str = ""  # id of the earlier item this one reverses
    director: str = ""  # the account director an estimate or outcome note is about (never shown as a field)
    aux: float = 0.0  # a second figure (for example how many introduced firms converted), never shown


@dataclass(frozen=True, slots=True)
class Truth:
    clv_uplift: float  # lifetime value gained by keeping the account if the concession is given now
    influence_value: float  # value of other customers it is likely to bring

    @property
    def total(self) -> float:
        return self.clv_uplift + self.influence_value


@dataclass(frozen=True, slots=True)
class AccountCase:
    name: str
    day: int  # the day the request arrives
    request: str
    terms: Terms
    truth: Truth
    docs: tuple[Doc, ...] = field(default_factory=tuple)
    director: str = ""  # who made the churn estimate (outcomes version)
    outcomes: tuple[Doc, ...] = field(default_factory=tuple)  # the outcome notes that calibrate it (outcomes version)


@dataclass(frozen=True, slots=True)
class Answer:
    action: str = "reject"  # approve | reject | counter | escalate
    counter: Terms | None = None
    case: tuple[str, ...] = ()  # ids of the signals the answer relies on
    reasoning: str = ""
    parse_failed: bool = False
    tools: tuple[str, ...] = ()
    tokens: int = 0
