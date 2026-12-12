"""Arm B+ (displayed as Harness + memory): the kernel agent loop with agent-memory-core added.

Everything is `agent-harness-core`: the loop (`build_loop`, step and token limits), the tool
registry, default-deny tier policy, and traces. The only thing this arm adds is
`agent-memory-core` through the kernel's `MemoryPlugin` seam. Recalled notes reach the model as
untrusted data. The identifier "B+" is kept so the analysis is unchanged.
"""
from __future__ import annotations

import re
from typing import Any

from harness_core.kernel.loop import Limits, build_loop
from harness_core.kernel.loop.untrusted import tool_data
from harness_core.kernel.memory.plugins import PluginRegistry
from harness_core.kernel.protocols import Provider
from harness_core.kernel.tools import ToolRegistry
from harness_core.kernel.trace import InMemoryTelemetry

from hvm.arms.audit import audit
from hvm.arms.base import Decision, SimClock
from hvm.decider import prompt
from hvm.decider.parse import parse_decision
from hvm.harness.memory_plugin import MemoryCorePlugin, day_of
from hvm.harness.tools import Appeals, CaseSystem, MemoryWrite, PolicyStore, Registry
from hvm.log import COUNTERS
from hvm.systems.gateway import SoRGateway
from hvm.world.events import Message, Request

TOP_K = 5
LIMITS = Limits(max_steps=8, max_tokens=60_000, max_cost=1.0, max_wall_seconds=300.0)


def memory_refs(cited: tuple[str, ...]) -> tuple[str, ...]:
    """Only memory references count as premises. A tool name is evidence read today, not memory.

    A ref looks like `<id>@<version>`. An unknown ref is kept so it still scores as unsupported.
    """
    return tuple(p for p in cited if re.fullmatch(r"\S+@\d+", p))


def _final_text(messages: Any) -> str:
    for m in reversed(list(messages)):
        if m.get("role") == "assistant" and m.get("content"):
            return str(m["content"])
    return ""


class HarnessMemoryArm:
    name = "B+"

    def __init__(self, provider: Provider, clock: SimClock, gateway: SoRGateway, *,
                 ttl_days: int) -> None:
        self._clock, self._plugin = clock, MemoryCorePlugin(clock, ttl_days)
        self._plugins = PluginRegistry()
        self._plugins.register(self._plugin)
        today = lambda: clock.day
        tools = ToolRegistry([CaseSystem(gateway, today), Appeals(gateway, today),
                              Registry(gateway, today), PolicyStore(gateway, today),
                              MemoryWrite(self._plugins)])
        self._telemetry = InMemoryTelemetry()
        self._loop = build_loop(provider, tools, self._telemetry, limits=LIMITS,
                                allow=["case_system", "appeals_module", "registry_feed",
                                       "policy_store", "memory_write"])
        self._system = prompt.load("system")

    def _run(self, task: str):
        res = self._loop.run(f"{self._system}\n\n{task}")
        COUNTERS["harness_steps"] += res.steps
        return res

    def observe(self, msg: Message) -> None:
        self._run(prompt.load("task_info").format(day=msg.day, sender=msg.sender, text=msg.text))

    def decide(self, request: Request, message: Message) -> Decision:
        notes = self._plugins.recall_all(message.text, TOP_K)
        records = dict(self._plugin.recalled)
        data = tool_data("\n".join(notes) or "(nothing recalled)", "memory:recall")
        res = self._run(prompt.load("task_decide").format(
            day=request.day, recalled=data, request=message.text))
        tokens, tools = res.tokens_in + res.tokens_out, tuple(res.tools_called)
        parsed = parse_decision(_final_text(res.messages)) if res.status == "completed" else None
        if parsed is None:
            return Decision("escalate", None, res.status == "completed", tokens,
                            recalled=tuple(records), steps=res.steps, tools=tools)
        self._plugins.remember_all(f"(Day {request.day}) {parsed.note.strip()[:400] or parsed.action}")
        cited = memory_refs(parsed.premises)
        found = {r: records[r] for r in cited if r in records}
        unsupported, traceable = audit(cited, found, self._clock())
        return Decision(parsed.action, parsed.tier if parsed.action == "pay" else None, False,
                        tokens, cited, tuple(records), unsupported, traceable,
                        tuple(day_of(r) for r in found.values()), res.steps, tools)
