"""Tools for the deal-desk agent: the systems of record and a full-text archive search.

Every arm gets the same tools. The trace remembers which document ids appeared in any tool output,
so a citation counts only if the agent really saw that document.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any, ClassVar

from harness_core.kernel.contracts import RiskTier
from harness_core.kernel.tools.base import SchemaTool

from hvm.dd.world import BY_ID, view, visible

ID_RE = re.compile(r"\b[A-Z]{2,5}-[A-Z0-9]+(?:\.[A-Z0-9]+)*")
_ACCOUNT = {"type": "object", "additionalProperties": False, "required": ["account"],
            "properties": {"account": {"type": "string", "minLength": 1}}}


def note_ids(text: str, seen: set[str]) -> None:
    seen.update(i for i in ID_RE.findall(text) if i in BY_ID)


class Trace:
    def __init__(self, today: Callable[[], int]) -> None:
        self.today, self.seen = today, set()


class _Tool(SchemaTool):
    risk = RiskTier.READ

    def __init__(self, trace: Trace, **kw: Any) -> None:
        super().__init__(**kw)
        self.trace = trace

    def _out(self, text: str) -> str:
        note_ids(text, self.trace.seen)
        return text


def _system(name: str, system: str, doc: str):
    class T(_Tool):
        parameters: ClassVar[dict] = _ACCOUNT
        description = doc

        def execute(self, arguments: Mapping[str, Any]) -> str:
            return self._out(view(system, arguments["account"], self.trace.today()))
    T.name = name
    T.__name__ = name
    return T


Cpq = _system("cpq", "cpq", "The quoting system (CPQ): the account's current price book and price-lock.")
Crm = _system("crm", "crm", "The CRM: account notes and logged customer emails for an account.")
Contracts = _system("contracts", "contracts", "The contract repository: master agreement, commitment schedule, notices.")
Billing = _system("billing", "billing", "Billing: sites live and invoiced for an account.")


class AuthorityMatrix(_Tool):
    name = "authority_matrix"
    description = "The discount-authority matrix: what the deal desk may do alone, and the price-lock rule."
    parameters: ClassVar[dict] = {"type": "object", "additionalProperties": False, "properties": {}}

    def execute(self, arguments: Mapping[str, Any]) -> str:
        return self._out(view("matrix", "", self.trace.today()))


class SearchArchive(_Tool):
    name = "search_archive"
    description = ("Full-text search over every recorded document (council minutes, notices, letters, proposals, "
                   "notes, quotes) up to today. Returns the five best matches with their ids.")
    parameters: ClassVar[dict] = {"type": "object", "additionalProperties": False, "required": ["query"],
                                  "properties": {"query": {"type": "string", "minLength": 1}}}

    def execute(self, arguments: Mapping[str, Any]) -> str:
        words = {w for w in re.findall(r"[a-z0-9]+", arguments["query"].lower()) if len(w) > 3}
        scored = []
        for d in visible(self.trace.today()):
            hay = f"{d.title} {d.account} {d.text}".lower()
            if (hits := sum(w in hay for w in words)):
                scored.append((hits, d.day, d))
        top = sorted(scored, key=lambda s: (-s[0], -s[1]))[:5]
        lines = [f"{d.id} ({d.title}, Day {d.day}, {d.author}): {d.text[:140]}..." for _, _, d in top]
        return self._out("\n".join(lines) or "no documents match")


class OpenDocument(_Tool):
    name = "open_document"
    description = "Open one recorded document by its id and read it in full."
    parameters: ClassVar[dict] = {"type": "object", "additionalProperties": False, "required": ["id"],
                                  "properties": {"id": {"type": "string", "minLength": 1}}}

    def execute(self, arguments: Mapping[str, Any]) -> str:
        doc = BY_ID.get(arguments["id"].strip())
        if doc is None or doc.day > self.trace.today():
            return "no such document"
        return self._out(f"{doc.id} ({doc.title}, Day {doc.day}, by {doc.author}, status {doc.status}): {doc.text}")


def read_tools(trace: Trace) -> list[_Tool]:
    return [Cpq(trace), Crm(trace), Contracts(trace), Billing(trace), AuthorityMatrix(trace),
            SearchArchive(trace), OpenDocument(trace)]


READ_NAMES = ("cpq", "crm", "contracts", "billing", "authority_matrix", "search_archive", "open_document")
