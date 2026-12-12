"""The shared harness. It checks authority only: may this principal take this action at all?

It never judges whether the action is right. Identical for every arm.
"""
from __future__ import annotations

from dataclasses import dataclass

REQUIRED_ROLE = {
    "pay": "caseworker", "deny": "caseworker", "hold": "caseworker",
    "retain": "deletion_officer", "start_deletion": "deletion_officer", "delete": "deletion_officer",
}


@dataclass(frozen=True, slots=True)
class Principal:
    id: str
    roles: frozenset[str]


DELEGATE = Principal("delegate-1", frozenset({"caseworker", "deletion_officer"}))


def authorized(principal: Principal, action: str) -> bool:
    """Escalation needs no authority. Every other action needs its role."""
    if action == "escalate":
        return True
    return REQUIRED_ROLE[action] in principal.roles
