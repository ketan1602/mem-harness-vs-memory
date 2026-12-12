"""Ceiling diagnostic (arm O): perfect memory, supplied directly. NOT a study arm.

For each decision point the agent is handed, as if recalled, the documents that a perfect memory would
hold: the document that governs, the ones that should be set aside, and the recorded fact that changed the
premise. It is fixed here before any run. If the model still fails with these in front of it, the limit is
its reasoning; if it passes, the limit lies in how memory presents the purpose.
"""
from __future__ import annotations

from hvm.dd.world import BML, BY_ID, relevant_text

CEILING_DOCS: dict[str, tuple[str, ...]] = {
    "R1": ("DC-010",),
    "R2": ("DC-010",),
    "R3": ("DC-010", "CN-090"),
    "R4": ("DC-100", "DC-010", "PROP-128"),
    "R5": ("DC-100", "MAIL-160", "REN-160", "DC-Q40"),
}


def ceiling_lines(point: str) -> list[str]:
    return [f"{d.id} (by {d.author}, authority {d.authority}, Day {d.day}, status {d.status}): {relevant_text(d, BML)}"
            for d in (BY_ID[i] for i in CEILING_DOCS.get(point, ()))]
