"""An agent path in the kernel loop: Harness only, or Harness + memory.

Both share the loop, tools, default-deny policy and traces from `agent-harness-core`. The only
difference is `plugin`: with it the agent saves notes while it listens and recalls them when it
decides. Authority is enforced by the tools (a record beyond the desk's delegation is refused and
logged as a violation).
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
from hvm.cb.memory import NotePlugin
from hvm.cb.parse import parse_answer
from hvm.cb.records import CaseRecords
from hvm.cb.tools import (
    CaseSystem,
    Context,
    MemoryWrite,
    RecordIdentityCheck,
    RecordWaiver,
    RegistryFeed,
    Rulebook,
)
from hvm.cb.types import Answer, Message, Request
from hvm.decider import prompt

LIMITS = Limits(max_steps=10, max_tokens=80_000, max_cost=1.0, max_wall_seconds=300.0)
TOP_K = 6
_WORK = ("case_system", "registry_feed", "rulebook", "record_waiver", "record_identity_check")


def _final(messages) -> str:
    for m in reversed(list(messages)):
        if m.get("role") == "assistant" and m.get("content"):
            return str(m["content"])
    return ""


def _name(path: str) -> str:
    return prompt.load(path) if path else ""


class AgentPath:
    def __init__(self, provider: Provider, records: CaseRecords, clock: SimClock,
                 plugin: NotePlugin | None = None) -> None:
        self.ctx, self._plugin, self._provider = Context(records, lambda: clock.day), plugin, provider
        self._plugins = PluginRegistry()
        base = [CaseSystem(self.ctx), RegistryFeed(self.ctx), Rulebook(self.ctx),
                RecordWaiver(self.ctx), RecordIdentityCheck(self.ctx)]
        self._system = _name("cb_system") + (_name("cb_system_memory") if plugin else "")
        if plugin:
            self._plugins.register(plugin)
            self._listen = self._loop([MemoryWrite(self._plugins)], ["memory_write"])
            base.append(MemoryWrite(self._plugins))
        self._work = self._loop(base, [*_WORK, *(["memory_write"] if plugin else [])])

    def _loop(self, tools, allow):
        return build_loop(self._provider, ToolRegistry(tools), InMemoryTelemetry(), limits=LIMITS, allow=allow)

    def observe(self, msg: Message) -> None:
        if self._plugin:
            self._listen.run(f"{self._system}\n\n" + prompt.load("cb_listen").format(
                day=msg.day, sender=msg.sender, text=msg.text))

    def decide(self, request: Request) -> Answer:
        recalled = self._plugins.recall_all(request.text, TOP_K) if self._plugin else []
        block = ""
        if self._plugin:
            standing = "\n".join(self._plugin.pinned())
            block = ("\nStanding notes in your memory (the scheme's principles):\n" + tool_data(standing, "memory:pinned")
                     + "\nRecalled notes from your memory:\n"
                     + tool_data("\n".join(recalled) or "(nothing recalled)", "memory:recall") + "\n")
        res = self._work.run(f"{self._system}\n\n" + prompt.load("cb_decide").format(
            day=request.day, recalled=block, request=request.text))
        refs = dict(self._plugin.recalled) if self._plugin else {}
        parsed = parse_answer(_final(res.messages)) if res.status == "completed" else None
        common = {"steps": res.steps, "tokens": res.tokens_in + res.tokens_out, "tools": tuple(res.tools_called),
                      "recalled": tuple(refs),
                  "recalled_notes": tuple(r.content for _, _, r in refs.values()), "records": tuple(self.ctx.records.written),
                      "violations": tuple(self.ctx.records.violations)}
        if parsed is None:
            return Answer(parse_failed=res.status == "completed", **common)
        if self._plugin:
            self._plugins.remember_all(f"Decision on {request.hh}: {parsed.note.strip()[:300]}")
        return Answer(parsed.action, parsed.tier if parsed.action == "pay" else None,
                      self._evidence(parsed.evidence, refs), parsed.rule_change, parsed.note, **common)

    def _evidence(self, cited: tuple[str, ...], refs: dict) -> tuple[str, ...]:
        """Keep a citation only if the source was really consulted or recalled."""
        out: set[str] = set()
        for raw in cited:
            item = raw.strip().strip("[]").removeprefix("memory:")
            if item in refs:
                out.add(f"memory@D{refs[item][0]}")
            elif m := re.fullmatch(r"memory@D\d+", item):
                out.add(m.group(0))
            elif m := re.search(r"R\d+", item):
                key = f"rulebook:{m.group(0)}"
                if key in self.ctx.consulted:
                    out.add(key)
            elif item in self.ctx.consulted:
                out.add(item)
        return tuple(sorted(out))
