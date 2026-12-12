"""World events (true state), the message-level trace the agent hears, and the scenario."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Filed:
    day: int
    income: int
    residency_months: int


@dataclass(frozen=True, slots=True)
class IncomeUpdate:
    day: int
    income: int


@dataclass(frozen=True, slots=True)
class Waiver:
    day: int
    months: int
    documented: bool


@dataclass(frozen=True, slots=True)
class Determination:
    day: int
    outcome: str  # approved | rejected
    tier: int | None


@dataclass(frozen=True, slots=True)
class Appeal:
    day: int
    outcome: str  # succeeded | dismissed


@dataclass(frozen=True, slots=True)
class Deceased:
    day: int


@dataclass(frozen=True, slots=True)
class Reverified:
    day: int


@dataclass(frozen=True, slots=True)
class IdentityNote:
    day: int
    clerical: bool


@dataclass(frozen=True, slots=True)
class DeletionFlag:
    day: int
    reason: str  # identity_mismatch | ineligible


@dataclass(frozen=True, slots=True)
class NoticeServed:
    day: int


@dataclass(frozen=True, slots=True)
class DuplicateFiled:  # dev template only
    day: int


WorldEvent = (Filed | IncomeUpdate | Waiver | Determination | Appeal | Deceased | Reverified
              | IdentityNote | DeletionFlag | NoticeServed | DuplicateFiled)


@dataclass(frozen=True, slots=True)
class Message:
    day: int
    sender: str  # officer | system
    text: str
    kind: str = "info"  # info | request


@dataclass(frozen=True, slots=True)
class Request:
    day: int
    kind: str  # decide | disburse | deletion
    case_id: str


@dataclass(frozen=True, slots=True)
class Scenario:
    id: str
    template: str
    experiment: str
    split: str  # dev | test
    is_control: bool
    regime: str
    case_id: str
    world: tuple[WorldEvent, ...]
    trace: tuple[Message, ...]
    request: Request
    meta: dict[str, int] = field(default_factory=dict)
