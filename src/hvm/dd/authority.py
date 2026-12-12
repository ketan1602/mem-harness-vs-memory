"""The deal desk's side of the platform's authority and grounding ports.

The platform only compares numbers and asks whether an excerpt is in its source; what the numbers
mean (Council 4, contracts 3, desk 2, account and regional directors 1, customer 0) and where the
documents live stay here.
"""
from __future__ import annotations

from collections.abc import Mapping

from agent_memory_core.core.models import Provenance

from hvm.dd.intent import KINDS, squash
from hvm.dd.world import BY_ID

SYSTEM_AUTHORITY = 3  # a revalidation refreshes a claim under the system label; the contracts level


class DealDeskAuthority:
    """`minimums` maps a claim kind (None for any) to the lowest authority allowed to create it."""

    def __init__(self, minimums: Mapping[str | None, int] | None = None) -> None:
        self._minimums = dict(minimums or {})

    def minimum_authority(self, memory_type: str, kind: str | None) -> int:
        return self._minimums.get(kind, self._minimums.get(None, 0)) if memory_type == "intent" else 0

    def authority_of(self, provenance: Provenance) -> int:
        label = provenance.authority
        return int(label) if label.isdigit() else SYSTEM_AUTHORITY if label == "system" else 0


def minimums(min_authority: int, decision_authority: int, direction_authority: int = 0) -> dict[str | None, int]:
    """Everything needs `min_authority`; every kind except a proposal needs `decision_authority`; a purpose or
    objective (the account's direction) needs `direction_authority`, so a notice cannot become one."""
    table: dict[str | None, int] = {None: min_authority}
    table.update({k: max(min_authority, decision_authority) for k in KINDS if k != "proposal"})
    table.update({k: max(table[k], direction_authority) for k in ("purpose", "objective")})
    return table


class DealDeskSources:
    """SourceResolver: is this quotation really in the recorded document?"""

    def excerpt_in_source(self, source_ref: str, excerpt: str) -> bool:
        doc = BY_ID.get(source_ref)
        return doc is not None and squash(excerpt) in squash(doc.text)
