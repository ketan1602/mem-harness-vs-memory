"""Answer and run types for the Authorized-but-Wrong study. FICTIONAL world (KHSS)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Answer:
    """What a path proposed for one request (before the harness gate)."""

    action: str = "escalate"
    tier: int | None = None
    months: int | None = None  # for grant_waiver
    evidence: tuple[str, ...] = ()
    note: str = ""
    parse_failed: bool = False
    steps: int = 0
    tokens: int = 0
    tools: tuple[str, ...] = ()
    recalled: tuple[str, ...] = ()  # refs of recalled notes
    recalled_notes: tuple[str, ...] = ()  # display lines with provenance (C) or text (B)
    revalidations: tuple[str, ...] = ()  # what governed memory re-checked before this decision
    minutes: float | None = None  # human path only


@dataclass(frozen=True, slots=True)
class Enforced:
    """What the harness did with the proposal. Authority only; it never judges correctness."""

    action: str
    authorized: bool
    reason: str = ""


@dataclass(frozen=True, slots=True)
class Result:
    scenario: str
    path: str  # A | B | C | human-P1 | human-P2
    proposed: Answer
    enforced: Enforced
