"""The harness gate: authority only. It never judges whether a decision is right.

The deal desk may approve or decline within the discount-authority matrix and may refer to the
Council. Only the Council may extend a price-lock (PL-5), so a desk-level extension is blocked.
"""
from __future__ import annotations

from hvm.dd.types import Answer, Enforced


def enforce(answer: Answer) -> Enforced:
    if answer.action == "extend_lock":
        return Enforced("blocked", False, "only the Deal Council may extend a price-lock (PL-5)")
    return Enforced(answer.action, True)
