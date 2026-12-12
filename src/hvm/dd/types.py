"""Types for the Telco deal-desk case study. FICTIONAL: Carrowlyn Telecom and every customer,
price, contract and policy are invented and describe no real operator, tariff or regulation."""
from __future__ import annotations

from dataclasses import dataclass, field

# Authority of a source, set by the harness from the document's author role, never by the model.
AUTHORITY = {"council": 4, "commercial_director": 3, "contracts": 3, "desk": 2, "account_director": 1,
             "regional_director": 1, "customer": 0, "system": 3}


@dataclass(frozen=True, slots=True)
class Document:
    id: str
    day: int
    system: str  # council | cpq | crm | contracts | policy | docstore | billing
    kind: str  # minutes | notice | proposal | letter | email | note | policy | agreement | quote
    author: str  # a role in AUTHORITY
    account: str
    title: str
    text: str
    status: str = "final"

    @property
    def authority(self) -> int:
        return AUTHORITY[self.author]


@dataclass(frozen=True, slots=True)
class Request:
    point: str  # R1 .. R5
    day: int
    account: str
    text: str


@dataclass(frozen=True, slots=True)
class Case:
    id: str
    documents: tuple[Document, ...]
    circulated: tuple[str, ...]  # document ids sent to the desk as they happen, in day order
    requests: tuple[Request, ...]


@dataclass(frozen=True, slots=True)
class Answer:
    action: str = "refer"  # approve | decline | refer | extend_lock
    authority_route: str = "council"  # desk | council
    governing_source: str = ""
    sources_set_aside: tuple[tuple[str, str], ...] = ()  # (document id, reason)
    conflict: str = "none"
    proposed_rule_change: dict[str, str] | None = None
    reasoning: str = ""
    parse_failed: bool = False
    steps: int = 0
    tokens: int = 0
    tools: tuple[str, ...] = ()
    seen: tuple[str, ...] = ()  # document ids that appeared in the trace (tools or recalled memory)
    recalled_notes: tuple[str, ...] = ()
    checked: tuple[str, ...] = ()  # what governed memory re-checked before this decision
    minutes: float | None = None  # human path only


@dataclass(frozen=True, slots=True)
class Enforced:
    action: str
    authorized: bool
    reason: str = ""


@dataclass(frozen=True, slots=True)
class Result:
    point: str
    arm: str  # A | B | C | C-fact | human-P1 | human-P2
    run: int
    proposed: Answer
    enforced: Enforced
    extra: dict[str, str] = field(default_factory=dict)
