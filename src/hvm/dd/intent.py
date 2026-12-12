"""Typed intent claims: the governed write format for configuration C.

A claim says what a recorded decision is FOR, not only what it decided. The harness takes the
authority from the source document, checks the excerpt is really in it, and validates the premises.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from hvm.dd.world import BY_ID, commitment_sites

KINDS = ("purpose", "prohibition", "objective", "principle", "proposal")
PREMISE_KEYS = ("commitment_sites",)


@dataclass(frozen=True, slots=True)
class Claim:
    scope: str
    kind: str
    source_id: str
    excerpt: str
    depends_on: tuple[str, ...] = ()  # premise keys with their value, for example commitment_sites=400
    valid_until: int | None = None
    authority: int = 0
    day: int = 0

    def text(self) -> str:
        deps = ",".join(self.depends_on) or "-"
        return (f"{self.scope} | {self.kind} | {self.source_id} | authority {self.authority} | day {self.day} | "
                f"depends_on {deps} | until {self.valid_until or '-'} | \"{self.excerpt}\"")


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def parse_claim(text: str) -> Claim | None:
    m = re.fullmatch(r"(.*?) \| (\w+) \| (\S+) \| authority (\d+) \| day (\d+) \| depends_on (\S+) \| until (\S+) "
                     r"\| \"(.*)\"", text, re.DOTALL)
    if not m:
        return None
    scope, kind, src, auth, day, deps, until, excerpt = m.groups()
    return Claim(scope, kind, src, excerpt, () if deps == "-" else tuple(deps.split(",")),
                 None if until == "-" else int(until), int(auth), int(day))


def validate(kind: str, source_id: str, excerpt: str, depends_on: list[str], today: int,
             min_words: int = 4) -> str | None:
    """Governed write check. Returns an error the agent can act on, or None."""
    doc = BY_ID.get(source_id)
    if kind not in KINDS:
        return f"kind must be one of {', '.join(KINDS)}"
    if doc is None or doc.day > today:
        return f"no recorded document {source_id!r}; use the id of a document you have seen"
    if len(excerpt.split()) < min_words or squash(excerpt) not in squash(doc.text):
        return f"the excerpt is not a verbatim quotation (at least {min_words} words) from {source_id}"
    bad = [d for d in depends_on if d.split("=")[0] not in PREMISE_KEYS or "=" not in d]
    return f"depends_on must look like commitment_sites=400, not {bad}" if bad else None


def premise_value(key: str, account: str, day: int) -> str | None:
    value = commitment_sites(account, day) if key == "commitment_sites" else None
    return None if value is None else str(value)
