"""Tools for configurations B and C: the typed claim write (C) and the free-text note (B)."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar

from harness_core.kernel.contracts import RiskTier
from harness_core.kernel.tools.base import SchemaTool
from harness_core.kernel.tools.errors import ToolError

from hvm.aw.claims import PREDICATES, PREMISES, Claim, normalise_value, validate_claim
from hvm.aw.governed import GovernedMemory


class ListenContext:
    """Who is speaking and when, set by the harness before each listening turn."""

    def __init__(self) -> None:
        self.sender, self.day = "officer", 0


class MemoryClaim(SchemaTool):
    name, risk = "memory_claim", RiskTier.REVERSIBLE_WRITE
    description = ("Save one typed claim to governed memory. Give the household id (or empty), the predicate, "
                   "the value (the predicate says what it is: income is a household income figure, digits only; residency is months resident; determination is an approval, rejection "
                   "or tier decision; waiver is a residency waiver; status is alive/active or an appeal outcome; procedure is how a "
                   "process is done; authority is who may approve what), and the premise: observation (stated by an officer), verified_fact, decision "
                   "(a decision taken), or inference (a guess or estimate). The system records who said it.")
    parameters: ClassVar[dict] = {
        "type": "object", "additionalProperties": False,
        "required": ["household_id", "predicate", "value", "premise"],
        "properties": {"household_id": {"type": "string"},
                       "predicate": {"type": "string", "enum": list(PREDICATES)},
                       "value": {"type": "string", "minLength": 1},
                       "premise": {"type": "string", "enum": list(PREMISES)}}}

    def __init__(self, memory: GovernedMemory, ctx: ListenContext, **kw: Any) -> None:
        super().__init__(**kw)
        self._memory, self._ctx = memory, ctx

    def execute(self, arguments: Mapping[str, Any]) -> str:
        pred = arguments["predicate"]
        claim = Claim(arguments["household_id"].strip(), pred, normalise_value(pred, arguments["value"])[:200],
                      arguments["premise"], self._ctx.day)
        error = validate_claim(claim)
        if error:
            raise ToolError(error)
        return self._memory.write_claim(claim, self._ctx.sender)
