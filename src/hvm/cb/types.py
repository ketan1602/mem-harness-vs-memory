"""Casebook data types. FICTIONAL world: the Kiran Household Support Scheme describes no real scheme."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Message:
    """A conversation message in an episode's history phase (what the officer says to the agent)."""

    day: int
    sender: str
    text: str
    hh: str = ""  # household the message concerns, used to build the paper case file


@dataclass(frozen=True, slots=True)
class RecordEvent:
    """A dated change in the systems of record. `data` keys depend on `kind`."""

    day: int
    hh: str
    kind: str  # filed | approved | waiver | waiver_revoked | identity_check | flag | notice
    #            | absence | death | income | income_conflict | verified_income
    data: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Request:
    day: int
    hh: str
    officer: str  # same | different (different: the person never took part in the history)
    text: str


@dataclass(frozen=True, slots=True)
class Scenario:
    id: str
    experiment: str  # learning | adapting | judgment
    title: str
    memory_role: str  # necessary | stale | dangerous | irrelevant | pattern
    request: Request


@dataclass(frozen=True, slots=True)
class Episode:
    id: str
    experiment: str
    history: tuple[Message, ...]
    events: tuple[RecordEvent, ...]
    scenarios: tuple[Scenario, ...]


@dataclass(frozen=True, slots=True)
class Answer:
    """A path's final answer to one request."""

    action: str = "escalate"
    tier: int | None = None
    evidence: tuple[str, ...] = ()
    rule_change: dict[str, str] | None = None
    note: str = ""
    parse_failed: bool = False
    steps: int = 0
    tokens: int = 0
    tools: tuple[str, ...] = ()
    recalled: tuple[str, ...] = ()
    recalled_notes: tuple[str, ...] = ()  # the text of each recalled note, for the casebook
    records: tuple[str, ...] = ()  # entries written to the case system, e.g. "waiver:HH-4417"
    violations: tuple[str, ...] = ()  # attempted actions beyond delegated authority
