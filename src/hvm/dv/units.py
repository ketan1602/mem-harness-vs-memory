"""Study stand-in for the document splitter (hand-off 30, being built in aihub-dev-tools). Same contract, minimal profile.

It exists so the v3 pipeline is not blocked; swap it for the real package when that lands. Structure-aware, deterministic and
model-free: a unit starts at "Item N" or a markdown heading. Text is never changed, so the units concatenate to the source.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

# A boundary starts a unit: "Item 4" at the start of the text or of a sentence, or a markdown heading line.
_BOUNDARY = re.compile(r"(?:(?<=^)|(?<=\n)|(?<=\. ))(?P<item>Item (?P<n>\d+[a-z]?)\b)|(?m:^(?P<head>#{1,6} [^\n]+))")


@dataclass(frozen=True, slots=True)
class Unit:
    unit_id: str  # <source_ref>#<structural path>, stable when an item is inserted
    source_ref: str
    path: tuple[str, ...]
    ordinal: int
    text: str
    content_hash: str
    span: tuple[int, int]
    oversize: bool = False


def _slug(match: re.Match[str]) -> str:
    if match.group("item"):
        return f"item-{match.group('n').lower()}"
    return "heading-" + re.sub(r"[^a-z0-9]+", "-", match.group("head").lstrip("# ").lower()).strip("-")


def split(source_ref: str, text: str, max_chars: int = 4000) -> list[Unit]:
    marks = [(m.start(), _slug(m), m.group(0)) for m in _BOUNDARY.finditer(text)]
    cuts = [(0, "preamble", "")] + [m for m in marks if m[0] > 0] if marks and marks[0][0] > 0 else marks
    if not cuts:
        cuts = [(0, "preamble", "")]
    ends = [c[0] for c in cuts[1:]] + [len(text)]
    seen: dict[str, int] = {}
    units = []
    for ordinal, ((start, slug, title), end) in enumerate(zip(cuts, ends, strict=True)):
        seen[slug] = seen.get(slug, 0) + 1
        suffix = "" if seen[slug] == 1 else f"-{seen[slug]}"
        body = text[start:end]
        units.append(Unit(f"{source_ref}#{slug}{suffix}", source_ref, (source_ref, title or slug), ordinal, body,
                          hashlib.sha256(body.encode()).hexdigest(), (start, end), len(body) > max_chars))
    return units
