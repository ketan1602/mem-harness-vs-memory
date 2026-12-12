"""Governed context assembly: governed memory builds the part of the prompt about intent.

Instead of a flat list of recalled lines, the harness lays the account's intent out by standing:
what is in force (most authoritative first), what no longer holds and why (with the content, so it
is not just a status line), proposals nobody with authority has decided, and statements from
sources with no authority. It states the authority order, which is true of the world for every arm,
and never says what to decide.
"""
from __future__ import annotations

from hvm.dd.intent import Claim
from hvm.dd.world import BY_ID

PROPOSALS = ("proposal",)


def _line(c: Claim) -> str:
    dep = f"; holds while {', '.join(c.depends_on)}" if c.depends_on else ""
    return f"  - {c.source_id}, a {c.kind}, authority {c.authority}, Day {c.day}{dep}: \"{c.excerpt}\""


def _block(title: str, lines: list[str], empty: str) -> list[str]:
    return [title, *(lines or [f"  ({empty})"]), ""]


def _rested_on(gone: Claim) -> str:
    """What the retired claim's own document decided to grant, quoted from that document (a recorded decision)."""
    doc = BY_ID.get(gone.source_id)
    start = doc.text.find("Decision:") if doc else -1
    first = doc.text[start:].split(". Rationale")[0].strip() if start >= 0 else ""
    return f'; what {gone.source_id} decided to grant on that basis: "{first}"' if first else ""


def render(account: str, in_force: list[Claim], retired: list[tuple[Claim, str]], link: bool = False,
           precedents: list[Claim] | None = None) -> str:
    decided = [c for c in in_force if c.kind not in PROPOSALS and c.authority >= 1]
    proposals = [c for c in in_force if c.kind in PROPOSALS and c.authority >= 1]
    low = [c for c in in_force if c.authority == 0]
    head = (f"What governed memory holds about {account}. Authority order: the Deal Council decides account strategy, "
            "ahead of the desk's own rules; a proposal decides nothing until the Council hears it.")
    questioned = [(c, w) for c, w in retired if link and w.startswith("premise failed")]
    gone = [f"  - {c.source_id}, a {c.kind}, authority {c.authority}, Day {c.day}: \"{c.excerpt}\" ({why})"
            for c, why in retired if (c, why) not in questioned]
    under = [f"  - {c.source_id}, a {c.kind}, authority {c.authority}, Day {c.day}: \"{c.excerpt}\" "
             f"({why}{_rested_on(c)})" for c, why in questioned]
    prec = [f"  - {c.source_id} ({c.scope}), Day {c.day}: \"{c.excerpt}\"" for c in precedents or []]
    return "\n".join([
        head, "",
        *_block("IN FORCE (most authoritative first):", [_line(c) for c in decided], "nothing"),
        *(_block("RATIONALE UNDER QUESTION (the premise it was recorded under has changed; what was decided under it is "
                 "shown):", under, "nothing") if link else []),
        *_block("NO LONGER HOLDS (retired because the stated reason failed or a higher authority replaced it):", gone, "nothing"),
        *_block("PROPOSALS NOT YET DECIDED:", [_line(c) for c in proposals], "none"),
        *_block("STATEMENTS AND REQUESTS FROM SOURCES WITH NO AUTHORITY, most recent three (information, not intent):",
                [_line(c) for c in low[:3]], "none"),
        *(_block("COUNCIL PRECEDENTS FROM OTHER ACCOUNTS (not rules for this account):", prec, "none") if link else [])]).rstrip()
