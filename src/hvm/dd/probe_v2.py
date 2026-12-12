"""Offline plumbing probe for case v2 (no model calls): is the intent really hidden from an account-name search, and does
memory still bind it to the account when the listener reads it?"""
from __future__ import annotations

from hvm.arms.base import SimClock
from hvm.dd.governed import GovernedIntent
from hvm.dd.tools import SearchArchive, Trace, note_ids
from hvm.dd.world import BY_ID, account_of, use_harbour

QUERIES = ("Brindlemark discount", "Brindlemark Logistics concession rationale", "Brindlemark price-lock",
           "Brindlemark strategy no new concessions", "Brindlemark purpose of the discount",
           "installation credit Brindlemark", "managed network discount rationale", "price-lock extension Council")
FINDING = ("MSA-001", "MSA-001 programme decisions", "Council minutes managed-network programme")
MINUTES = ("DC-010", "DC-100")
CLAIMS = {"DC-010": [("purpose", "the concession buys the multi-year managed-network footprint and the commitment for all 400 sites", ["commitment_sites=400"]),
                     ("prohibition", "It must not be used to price resale or wholesale-like volumes", [])],
          "DC-100": [("objective", "the account strategy for the programme changes from growth to margin protection and retention", ["commitment_sites=180"]),
                     ("prohibition", "No new concessions.", ["commitment_sites=180"])]}


def search_hits(day: int, queries: tuple[str, ...] = QUERIES) -> dict[str, set[str]]:
    """Per query, which minutes appear in the five best archive matches on `day`."""
    out = {}
    for q in queries:
        seen: set[str] = set()
        trace = Trace(lambda: day)
        trace.seen = seen
        SearchArchive(trace).execute({"query": q})
        out[q] = seen & set(MINUTES)
    return out


def bound_scope() -> dict[str, str]:
    return {m: account_of(BY_ID[m]) for m in MINUTES}


def memory_at(day: int) -> list[str]:
    clock = SimClock()
    mem = GovernedIntent(clock, decision_authority=3, direction_authority=4, dedupe=True, min_words=3)
    for doc_id in MINUTES:
        if BY_ID[doc_id].day <= day:
            clock.advance_to(max(clock.day, BY_ID[doc_id].day))
            for kind, excerpt, deps in CLAIMS[doc_id]:
                mem.write_claim(kind, doc_id, excerpt, deps, None)
    clock.advance_to(max(clock.day, day))
    mem.upkeep()
    lines = mem.recall_scoped("Brindlemark Logistics", 6) + [f"{c.source_id} {c.kind} (retired: {w})" for c, w in mem.retired]
    note_ids(" ".join(lines), set())
    return lines


if __name__ == "__main__":
    use_harbour()
    print("minute -> bound account:", bound_scope())
    for day in (95, 135, 165):
        print(f"Day {day} account-name and generic searches finding a minute:",
              {q: sorted(h) for q, h in search_hits(day).items() if h} or "none of 8")
        print(f"Day {day} searches that use the agreement id:", {q: sorted(h) for q, h in search_hits(day, FINDING).items()})
        print(f"Day {day} memory for the account:", *memory_at(day), sep="\n  ")
