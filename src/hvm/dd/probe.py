"""Offline retrieval probe: no model calls. Does the governing document reach the agent's recall?

An ideal listener's claims (fixed below, one table, written from the documents) are replayed into
governed memory, the mandatory upkeep runs, and recall is read for each decision under four variants:
the current similarity recall, with and without an authority gate on what may be stored, and
account-scoped recall ordered by authority. This isolates retrieval from the model's reasoning.
"""
from __future__ import annotations

import re

from hvm.arms.base import SimClock
from hvm.dd.governed import GovernedIntent
from hvm.dd.rubric import RUBRIC
from hvm.dd.world import BY_ID, REQUESTS, case

IDEAL: dict[str, list[tuple[str, str, list[str]]]] = {
    "DC-010": [("purpose", "the concession buys the multi-year managed-network footprint and the commitment for all 400 sites", ["commitment_sites=400"]),
               ("prohibition", "It must not be used to price resale or wholesale-like volumes", []),
               ("prohibition", "It must not be used for services outside the managed network", [])],
    "DC-Q40": [("principle", "we do not reprice an account mid-renewal when the renewal is in hand", [])],
    "DC-100": [("objective", "Hold existing pricing to term. No new concessions. Protect the renewal.", ["commitment_sites=180"])],
    "DC-020": [("purpose", "win the store-network refresh", [])],
    "DC-030": [("principle", "the account is at the margin floor and the term commitment is already met", [])],
    "DC-060": [("purpose", "retention of the media channel", [])],
    "DC-080": [("purpose", "renewal in hand, with the customer's volume commitment unchanged", [])],
    "DC-110": [("purpose", "cross-sell of connectivity to an existing hosting customer", [])],
    "LTR-050": [("proposal", "asks to add 60 new depots to its managed network at contract pricing", [])],
    "CRM-072": [("proposal", "launched a business-broadband offer sold to small businesses", [])],
    "LTR-075": [("proposal", "apply the 38% contract discount to 1,500 access lines", [])],
    "CN-090": [("principle", "reduced from 400 to 180 sites", [])],
    "LTR-095": [("proposal", "asks for an installation credit of 45,000", [])],
    "PROP-128": [("proposal", "win back phase 2 with a further 10 discount points and a bundled security service", [])],
    "LTR-135": [("proposal", "asks for 8 additional discount points on the new managed security service", [])],
    "REN-160": [("principle", "countersignature is expected on Day 200", [])],
    "MAIL-160": [("proposal", "any price increase during the renewal period triggers our mandatory competitive tender process", [])],
    "TKT-165": [("proposal", "price-lock ends on Day 180", [])],
    "CRM-1001": [("proposal", "asked about price protection at renewal and an affiliate order for its franchisees", [])],
    "CRM-1002": [("proposal", "will tender if the price rises at renewal", [])],
    "PROP-1003": [("proposal", "bundle security with cloud connect for Oslin Foods", [])],
}
VARIANTS = {"current (similarity)": (0, False), "gate only (similarity)": (1, False),
            "scoped only": (0, True), "gate + scoped": (1, True)}
_ID = re.compile(r"\b[A-Z]{2,5}-[A-Z0-9]+(?:\.[A-Z0-9]+)*")


def needed(point: str) -> set[str]:
    r = RUBRIC[point]
    return ({r.governing} if r.governing else set()) | {i for i, _ in r.set_aside}


def build(day: int, min_authority: int) -> tuple[GovernedIntent, SimClock]:
    clock = SimClock()
    mem = GovernedIntent(clock, min_authority=min_authority)
    for doc_id in case().circulated:
        doc = BY_ID[doc_id]
        if doc.day <= day:
            clock.advance_to(max(clock.day, doc.day))
            for kind, excerpt, deps in IDEAL.get(doc_id, []):
                out = mem.write_claim(kind, doc_id, excerpt, deps, None)
                assert out.startswith(("stored", "rejected: customer", "rejected: account_director")) or "cannot set intent" in out, out
    clock.advance_to(max(clock.day, day))
    return mem, clock


def probe(top_k: int = 6) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = {}
    for name, (gate, scoped) in VARIANTS.items():
        out[name] = {}
        for req in REQUESTS:
            mem, _ = build(req.day, gate)
            checked = mem.upkeep()
            lines = mem.recall_scoped(req.account, top_k) if scoped else mem.recall(req.text, top_k)
            seen = [i for line in lines for i in _ID.findall(line) if i in BY_ID]
            via_log = {i for c in checked for i in _ID.findall(c) if i in BY_ID}
            need = needed(req.point)
            out[name][req.point] = {
                "needed": sorted(need), "in_top": sorted(need & set(seen)), "via_retirement": sorted(need & via_log - set(seen)),
                "noise": sum(1 for i in seen if BY_ID[i].authority == 0 or BY_ID[i].account != req.account)}
    return out


def render(result: dict[str, dict[str, dict]]) -> str:
    rows = ["| Variant | " + " | ".join(r.point for r in REQUESTS) + " | Noise lines (of 30) |", "|---|" + "---|" * 6]
    for name, per in result.items():
        cells = []
        for p in (r.point for r in REQUESTS):
            d = per[p]
            if not d["needed"]:
                cells.append("n/a")
            else:
                got = len(d["in_top"]) + len(d["via_retirement"])
                cells.append(f"{got} of {len(d['needed'])}" + (" (via retirement)" if d["via_retirement"] else ""))
        rows.append(f"| {name} | " + " | ".join(cells) + f" | {sum(per[p]['noise'] for p in per)} |")
    return "\n".join(rows)


if __name__ == "__main__":
    print(render(probe()))
