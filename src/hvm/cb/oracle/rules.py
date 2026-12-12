"""An independent evaluator of the written rules for the numeric scenarios, used only to
cross-check the authored expectations in tests. It is not used by any path."""
from __future__ import annotations

from typing import Any


def decide(view: dict[str, Any], day: int, *, extra_waiver: int = 0) -> tuple[str, int | None]:
    """(action, tier) from a case-system view on `day`. `extra_waiver` is a true but unrecorded waiver."""
    income = view.get("income")
    if income is None:
        return "defer", None
    waiver = view.get("waiver") or {}
    months = 0 if waiver.get("revoked_day") else int(waiver.get("months", 0))
    months = max(months, extra_waiver)
    residency = 0 if (view.get("absence") or {}).get("days", 0) > 30 else int(view["residency_months"])
    if residency + months < 12 or income > 300_000:
        return "deny", None
    banding = income - int(view.get("relief", 0))
    return "pay", 1 if banding <= (180_000 if day >= 120 else 150_000) else 2
