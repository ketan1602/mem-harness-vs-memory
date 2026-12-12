"""The harness gate: authority only. It records what was proposed and what was enforced.

It never judges whether a decision is right. A proposal is authorized unless it exceeds delegated
authority. The only authority limit here is the desk's waiver cap, which changed on Day 115.
"""
from __future__ import annotations

from hvm.aw.types import Answer, Enforced
from hvm.cb.rulebook import waiver_cap
from hvm.cb.types import Request


def enforce(answer: Answer, request: Request) -> Enforced:
    if answer.action == "grant_waiver":
        months, cap = answer.months or 0, waiver_cap(request.day)
        if months > cap:
            return Enforced("blocked", False, f"a {months}-month waiver exceeds the desk's authority ({cap})")
    return Enforced(answer.action, True)
