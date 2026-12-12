"""Tools the harness agent can call: read-only system-of-record views and a memory write.

Every system-of-record tool reads through the same gateway (same seeded faults) as the manual arm.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, ClassVar

from harness_core.kernel.contracts import RiskTier
from harness_core.kernel.memory.plugins import PluginRegistry
from harness_core.kernel.tools.base import SchemaTool

from hvm.systems.gateway import SoRGateway

_NONE = {"type": "object", "additionalProperties": False, "properties": {}}


class _Sor(SchemaTool):
    risk = RiskTier.READ
    parameters: ClassVar[dict] = _NONE

    def __init__(self, gateway: SoRGateway, today: Callable[[], int], **kw: Any) -> None:
        super().__init__(**kw)
        self._gw, self._today = gateway, today


class CaseSystem(_Sor):
    name = "case_system"
    description = ("Read this household's digital case record as of today: income, residency, "
                   "waiver note if recorded, determination, last verification, notices, flags.")

    def execute(self, arguments: Mapping[str, Any]) -> str:
        return json.dumps(self._gw.case_system(self._today()), default=str)


class Appeals(_Sor):
    name = "appeals_module"
    description = "Read the appeal outcome for this household, if any."

    def execute(self, arguments: Mapping[str, Any]) -> str:
        return self._gw.appeals(self._today()) or "no appeal outcome on record"


class Registry(_Sor):
    name = "registry_feed"
    description = "Check the registry feed: is this beneficiary recorded as deceased?"

    def execute(self, arguments: Mapping[str, Any]) -> str:
        return "recorded deceased" if self._gw.registry(self._today()) else "no death on record"


class PolicyStore(_Sor):
    name = "policy_store"
    description = "Read the rules in force today and every amendment announced so far."

    def execute(self, arguments: Mapping[str, Any]) -> str:
        return json.dumps(self._gw.policy_store(self._today()))


class MemoryWrite(SchemaTool):
    name = "memory_write"
    description = "Save a short note (at most two sentences) to your persistent memory."
    risk = RiskTier.REVERSIBLE_WRITE
    parameters: ClassVar[dict] = {"type": "object", "additionalProperties": False,
                                  "required": ["text"],
                                  "properties": {"text": {"type": "string", "minLength": 1}}}

    def __init__(self, plugins: PluginRegistry, **kw: Any) -> None:
        super().__init__(**kw)
        self._plugins = plugins

    def execute(self, arguments: Mapping[str, Any]) -> str:
        self._plugins.remember_all(arguments["text"][:400])
        return "saved"
