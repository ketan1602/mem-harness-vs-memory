"""Read tools for case v3: the desk's archive, public research, opening a document, and the price check."""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, ClassVar

from harness_core.kernel.contracts import RiskTier
from harness_core.kernel.tools.base import SchemaTool

from hvm.dv.economics import (
    CONVERSION,
    FLOOR,
    Figures,
    Terms,
    clv_uplift,
    influence_value,
    margin,
    margin_lost,
)
from hvm.dv.types import CORPUS, INTERNAL
from hvm.dv.world import World

ID_RE = re.compile(r"\b[A-Z]{2}-\d{2}\b")
_QUERY = {"type": "object", "additionalProperties": False, "required": ["query"],
          "properties": {"query": {"type": "string", "minLength": 1}}}


class Trace:
    def __init__(self, today: int) -> None:
        self.today, self.seen = today, set()


class _Tool(SchemaTool):
    risk = RiskTier.READ

    def __init__(self, world: World, trace: Trace, **kw: Any) -> None:
        super().__init__(**kw)
        self.world, self.trace = world, trace

    def _out(self, text: str) -> str:
        self.trace.seen.update(i for i in ID_RE.findall(text) if i in self.world.by_id)
        return text

    def _search(self, query: str, systems: tuple[str, ...]) -> str:
        words = {w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 3}
        scored = [(sum(w in f"{d.title} {d.text}".lower() for w in words), d.day, d)
                  for d in self.world.visible(self.trace.today, systems)]
        top = sorted((s for s in scored if s[0]), key=lambda s: (-s[0], -s[1]))[:5]
        return self._out("\n".join(f"{d.id} ({d.title}, Day {d.day}, {d.system}): {d.text[:120]}..." for _, _, d in top)
                         or "no documents match")


class SearchArchive(_Tool):
    name, parameters = "search_archive", _QUERY
    description = "Full-text search over the desk's own records (CRM notes, emails, finance notes, quotes). Five best matches."

    def execute(self, arguments: Mapping[str, Any]) -> str:
        return self._search(arguments["query"], INTERNAL)


class Research(_Tool):
    name, parameters = "research", _QUERY
    description = "Research a company in public sources (press, analyst notes, directories). Five best matches."

    def execute(self, arguments: Mapping[str, Any]) -> str:
        return self._search(arguments["query"], CORPUS)


class KeptResearch(Research):
    """Research whose findings are added to memory as they come back (arm C), through the same guard as anything else it saves."""

    def __init__(self, world: World, trace: Trace, memory: Any, **kw: Any) -> None:
        super().__init__(world, trace, **kw)
        self._memory = memory

    def execute(self, arguments: Mapping[str, Any]) -> str:
        out = super().execute(arguments)
        for doc_id in dict.fromkeys(ID_RE.findall(out)):
            doc = self.world.by_id.get(doc_id)
            if doc is not None and doc.system in CORPUS:
                self._memory.write_signal(doc_id, doc.text)
        return out


class OpenDocument(_Tool):
    name = "open_document"
    description = "Open one record or public item by its id and read it in full."
    parameters: ClassVar[dict] = {"type": "object", "additionalProperties": False, "required": ["id"],
                                  "properties": {"id": {"type": "string", "minLength": 1}}}

    def execute(self, arguments: Mapping[str, Any]) -> str:
        doc = self.world.by_id.get(arguments["id"].strip())
        if doc is None or doc.day > self.trace.today:
            return "no such document"
        return self._out(f"{doc.id} ({doc.title}, Day {doc.day}, {doc.system}, by {doc.author}): {doc.text}")


class PriceCheck(_Tool):
    name = "price_check"
    description = "Margin for given terms, the Council's floor, and the profit given up below it. Use it instead of computing by hand."
    parameters: ClassVar[dict] = {
        "type": "object", "additionalProperties": False, "required": ["sites", "discount", "months"],
        "properties": {"sites": {"type": "integer", "minimum": 1}, "discount": {"type": "number", "minimum": 0, "maximum": 0.95},
                       "months": {"type": "integer", "minimum": 1}, "credit": {"type": "number", "minimum": 0}}}

    def execute(self, arguments: Mapping[str, Any]) -> str:
        t = Terms(int(arguments["sites"]), float(arguments["discount"]), int(arguments["months"]), float(arguments.get("credit", 0)))
        return f"margin {margin(t):.1%}; floor {FLOOR:.0%}; profit given up below the floor {margin_lost(t):,.0f}"


class ValueCheck(_Tool):
    name = "value_check"
    description = ("The Council's valuation of keeping a customer, from figures you found in the records and public sources: "
                   "annual spend, years to run, chance it leaves if refused, firms it introduced, and each firm's annual spend.")
    parameters: ClassVar[dict] = {
        "type": "object", "additionalProperties": False, "required": ["annual_spend", "years", "churn_risk"],
        "properties": {"annual_spend": {"type": "number", "minimum": 0}, "years": {"type": "integer", "minimum": 0},
                       "churn_risk": {"type": "number", "minimum": 0, "maximum": 1}, "introductions": {"type": "integer", "minimum": 0},
                       "intro_spend": {"type": "number", "minimum": 0},
                       "conversion": {"type": "number", "minimum": 0, "maximum": 1}}}

    def execute(self, arguments: Mapping[str, Any]) -> str:
        f = Figures(float(arguments["annual_spend"]), int(arguments["years"]), float(arguments["churn_risk"]),
                    int(arguments.get("introductions", 0)), float(arguments.get("intro_spend", 0)))
        conv = float(arguments.get("conversion", CONVERSION))
        return (f"value of avoiding churn {clv_uplift(f):,.0f}; value of influence {influence_value(f, conv):,.0f}; "
                f"total {clv_uplift(f) + influence_value(f, conv):,.0f}")


def read_tools(world: World, trace: Trace) -> list[_Tool]:
    return [SearchArchive(world, trace), Research(world, trace), OpenDocument(world, trace), PriceCheck(world, trace),
            ValueCheck(world, trace)]


READ_NAMES = ("search_archive", "research", "open_document", "price_check", "value_check")
