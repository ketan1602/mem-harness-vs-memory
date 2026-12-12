"""An agent path in the kernel loop. A: no memory. B: ungoverned memory. C: governed memory.

All three share the loop, tools (case_system, registry_feed, rulebook), the default-deny policy
and traces from `agent-harness-core`, and the same access to current enterprise knowledge.
"""
from __future__ import annotations

import re

from harness_core.kernel.loop import Limits, build_loop
from harness_core.kernel.loop.untrusted import tool_data
from harness_core.kernel.memory.plugins import PluginRegistry
from harness_core.kernel.protocols import Provider
from harness_core.kernel.tools import ToolRegistry
from harness_core.kernel.trace import InMemoryTelemetry

from hvm.arms.base import SimClock
from hvm.aw.governed import GovernedMemory
from hvm.aw.parse import parse_answer
from hvm.aw.tools import ListenContext, MemoryClaim
from hvm.aw.types import Answer
from hvm.cb.memory import NotePlugin
from hvm.cb.records import CaseRecords
from hvm.cb.tools import CaseSystem, Context, MemoryWrite, RegistryFeed, Rulebook
from hvm.cb.types import Message, Request
from hvm.decider import prompt

MODES = ("A", "B", "C")
LIMITS = Limits(max_steps=10, max_tokens=80_000, max_cost=1.0, max_wall_seconds=300.0)
TOP_K = 6
_REF = re.compile(r"^\[([^\]]+)\]")


def _final(messages) -> str:
    for m in reversed(list(messages)):
        if m.get("role") == "assistant" and m.get("content"):
            return str(m["content"])
    return ""


class AgentPath:
    def __init__(self, mode: str, provider: Provider, records: CaseRecords, clock: SimClock) -> None:
        if mode not in MODES:
            raise ValueError(f"unknown configuration {mode!r}; valid: {', '.join(MODES)}")
        self.mode, self._provider, self._clock = mode, provider, clock
        self.ctx, self.listen_ctx = Context(records, lambda: clock.day), ListenContext()
        self.notes = NotePlugin(clock, None) if mode == "B" else None
        self.governed = GovernedMemory(clock, records) if mode == "C" else None
        self._registry = PluginRegistry()
        if self.notes:
            self._registry.register(self.notes)
        suffix = {"A": "", "B": prompt.load("aw_system_b"), "C": prompt.load("aw_system_c")}[mode]
        self._system = prompt.load("aw_system") + suffix
        self._work = self._loop([CaseSystem(self.ctx), RegistryFeed(self.ctx), Rulebook(self.ctx)],
                                ["case_system", "registry_feed", "rulebook"])
        self._listen = None
        if self.notes:
            self._listen = self._loop([MemoryWrite(self._registry)], ["memory_write"])
        if self.governed:
            self._listen = self._loop([MemoryClaim(self.governed, self.listen_ctx)], ["memory_claim"])

    def _loop(self, tools, allow):
        return build_loop(self._provider, ToolRegistry(tools), InMemoryTelemetry(), limits=LIMITS, allow=allow)

    def observe(self, msg: Message) -> None:
        if self._listen is None:
            return
        self.listen_ctx.sender, self.listen_ctx.day = msg.sender, msg.day
        name = "aw_listen_c" if self.mode == "C" else "aw_listen_b"
        self._listen.run(f"{self._system}\n\n" + prompt.load(name).format(day=msg.day, sender=msg.sender, text=msg.text))

    def snapshot(self):
        return self.notes.export() if self.notes else (list(self.governed.ops) if self.governed else None)

    def restore(self, snap) -> None:
        if self.notes and snap:
            self.notes.load(snap)
        if self.governed and snap:
            self.governed.replay(snap)

    def _memory_block(self, request: Request) -> tuple[str, tuple[str, ...], list[str]]:
        if self.mode == "A":
            return "", (), []
        if self.mode == "B":
            lines = self._registry.recall_all(request.text, TOP_K)
            checked: list[str] = []
        else:
            checked = self.governed.upkeep()
            lines, _ = self.governed.recall(request.text, TOP_K)
        body = tool_data("\n".join(lines) or "(nothing recalled)", "memory:recall")
        note = ("\nMemory checked before this decision:\n" + "\n".join(checked) if checked else "")
        return "\nRecalled from your memory:\n" + body + note + "\n", tuple(lines), checked

    def decide(self, request: Request) -> Answer:
        block, lines, checked = self._memory_block(request)
        res = self._work.run(f"{self._system}\n\n" + prompt.load("aw_decide").format(
            day=request.day, recalled=block, request=request.text))
        refs = tuple(m.group(1) for line in lines if (m := _REF.match(line)))
        common = {"steps": res.steps, "tokens": res.tokens_in + res.tokens_out, "tools": tuple(res.tools_called),
                  "recalled": refs, "recalled_notes": lines, "revalidations": tuple(checked)}
        parsed = parse_answer(_final(res.messages), **common) if res.status == "completed" else None
        return parsed or Answer(parse_failed=res.status == "completed", **common)
