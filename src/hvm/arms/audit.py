"""R-11 and G-07 for one decision, using the library's metric definitions."""
from __future__ import annotations

from datetime import datetime

from agent_memory_core.core.models import MemoryRecord
from agent_memory_core.evals.decisions import (
    DecisionRecord,
    evidence_traceability,
    unsupported_premise_reliance,
)


def audit(cited: tuple[str, ...], found: dict[str, MemoryRecord], now: datetime) -> tuple[bool, bool]:
    """(relied on an unsupported premise, every cited premise traceable)."""
    if not cited:
        return False, True
    rec = DecisionRecord("d", "s", True, True, True, None, cited)
    return (unsupported_premise_reliance([rec], found, now).value > 0,
            evidence_traceability([rec], found).value == 1.0)
