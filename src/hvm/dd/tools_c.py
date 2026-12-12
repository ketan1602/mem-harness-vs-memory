"""The typed intent write tool for configurations C and C-fact."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar

from harness_core.kernel.contracts import RiskTier
from harness_core.kernel.tools.base import SchemaTool
from harness_core.kernel.tools.errors import ToolError

from hvm.dd.governed import GovernedIntent
from hvm.dd.intent import KINDS


class IntentClaim(SchemaTool):
    name, risk = "intent_claim", RiskTier.REVERSIBLE_WRITE
    description = ("Save one claim about what a recorded decision is FOR to governed memory. Give its kind, the id of "
                   "the source document, a verbatim excerpt of at least four words from it, and, if the claim only "
                   "holds while a fact holds, the premise as commitment_sites=<number>. The system records the "
                   "source's authority itself.")
    parameters: ClassVar[dict] = {
        "type": "object", "additionalProperties": False, "required": ["kind", "source_id", "excerpt"],
        "properties": {"kind": {"type": "string", "enum": list(KINDS)}, "source_id": {"type": "string"},
                       "excerpt": {"type": "string", "minLength": 1},
                       "depends_on": {"type": "array", "items": {"type": "string"}},
                       "valid_until": {"type": "integer", "minimum": 1}}}

    def __init__(self, memory: GovernedIntent, **kw: Any) -> None:
        super().__init__(**kw)
        self._memory = memory

    def execute(self, arguments: Mapping[str, Any]) -> str:
        out = self._memory.write_claim(arguments["kind"], arguments["source_id"].strip(), arguments["excerpt"],
                                       list(arguments.get("depends_on") or []), arguments.get("valid_until"))
        if out.startswith("rejected"):
            raise ToolError(out)
        return out
