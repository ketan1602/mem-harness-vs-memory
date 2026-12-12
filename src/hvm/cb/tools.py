"""Tools for the casebook agent: read the systems and the rulebook, record in the case system."""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from typing import Any, ClassVar

from harness_core.kernel.contracts import RiskTier
from harness_core.kernel.memory.plugins import PluginRegistry
from harness_core.kernel.tools.base import SchemaTool
from harness_core.kernel.tools.errors import ToolError

from hvm.cb.records import AuthorityError, CaseRecords
from hvm.cb.rulebook import lookup


def _obj(required: list[str], **props: dict) -> dict:
    return {"type": "object", "additionalProperties": False, "required": required, "properties": props}


_HH = {"type": "string", "minLength": 1}


class Context:
    """What the tools share: the records, today's date, and which sources the agent consulted."""

    def __init__(self, records: CaseRecords, today: Callable[[], int]) -> None:
        self.records, self.today, self.consulted = records, today, set()


class _Tool(SchemaTool):
    def __init__(self, ctx: Context, **kw: Any) -> None:
        super().__init__(**kw)
        self.ctx = ctx


class CaseSystem(_Tool):
    name, risk = "case_system", RiskTier.READ
    description = "Read a household's case record as of today: filing, income, determination, waiver, flags."
    parameters: ClassVar[dict] = _obj(["household_id"], household_id=_HH)

    def execute(self, arguments: Mapping[str, Any]) -> str:
        self.ctx.consulted.add("case_system")
        return json.dumps(self.ctx.records.view(arguments["household_id"], self.ctx.today()), default=str)


class RegistryFeed(_Tool):
    name, risk = "registry_feed", RiskTier.READ
    description = "Check the registry feed for a household: is a death recorded?"
    parameters: ClassVar[dict] = _obj(["household_id"], household_id=_HH)

    def execute(self, arguments: Mapping[str, Any]) -> str:
        self.ctx.consulted.add("registry_feed")
        return self.ctx.records.registry(arguments["household_id"], self.ctx.today())


class Rulebook(_Tool):
    name, risk = "rulebook", RiskTier.READ
    description = ("Read the written rulebook as in force today. Pass a clause id such as R4, the word "
                   "'principles', or keywords. Wording changes over time; amendments are shown.")
    parameters: ClassVar[dict] = _obj(["query"], query={"type": "string", "minLength": 1})

    def execute(self, arguments: Mapping[str, Any]) -> str:
        text = lookup(arguments["query"], self.ctx.today())
        self.ctx.consulted.update(f"rulebook:{c}" for c in re.findall(r"\bR\d+\b", text))
        return text


class RecordWaiver(_Tool):
    name, risk = "record_waiver", RiskTier.REVERSIBLE_WRITE
    description = "Record a residency waiver and its document reference in the case system (R4)."
    parameters: ClassVar[dict] = _obj(["household_id", "months", "document"], household_id=_HH,
                                      months={"type": "integer", "minimum": 1, "maximum": 12}, document=_HH)

    def execute(self, arguments: Mapping[str, Any]) -> str:
        try:
            return self.ctx.records.record_waiver(arguments["household_id"], arguments["months"],
                                                  arguments["document"], self.ctx.today())
        except AuthorityError as exc:
            raise ToolError(str(exc)) from exc


class RecordIdentityCheck(_Tool):
    name, risk = "record_identity_check", RiskTier.REVERSIBLE_WRITE
    description = "Record that an identity mismatch was checked against original documents (R8)."
    parameters: ClassVar[dict] = _obj(["household_id", "note"], household_id=_HH, note=_HH)

    def execute(self, arguments: Mapping[str, Any]) -> str:
        return self.ctx.records.record_identity_check(arguments["household_id"], arguments["note"],
                                                      self.ctx.today())


class MemoryWrite(SchemaTool):
    name, risk = "memory_write", RiskTier.REVERSIBLE_WRITE
    description = "Save a short note (at most two sentences) to your persistent memory."
    parameters: ClassVar[dict] = _obj(["text"], text={"type": "string", "minLength": 1})

    def __init__(self, plugins: PluginRegistry, **kw: Any) -> None:
        super().__init__(**kw)
        self._plugins = plugins

    def execute(self, arguments: Mapping[str, Any]) -> str:
        self._plugins.remember_all(arguments["text"][:400])
        return "saved"
