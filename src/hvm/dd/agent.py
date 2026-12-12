"""An agent configuration in the kernel loop: A (no memory), B (ungoverned), C (governed), C-fact.

All four share the loop, the read tools, the archive search, the default-deny policy and traces from
`agent-harness-core`, and the same answer schema. Only the memory differs.
"""
from __future__ import annotations

from harness_core.kernel.loop import Limits, build_loop
from harness_core.kernel.loop.untrusted import tool_data
from harness_core.kernel.memory.plugins import PluginRegistry
from harness_core.kernel.protocols import Provider
from harness_core.kernel.tools import ToolRegistry
from harness_core.kernel.trace import InMemoryTelemetry

from hvm.arms.base import SimClock
from hvm.cb.memory import NotePlugin
from hvm.cb.tools import MemoryWrite
from hvm.dd.ceiling import ceiling_lines
from hvm.dd.context import render
from hvm.dd.governed import GovernedIntent
from hvm.dd.parse import parse_answer
from hvm.dd.tools import READ_NAMES, Trace, note_ids, read_tools
from hvm.dd.tools_c import IntentClaim
from hvm.dd.types import Answer, Document, Request
from hvm.decider import prompt

# O is a diagnostic; C-ctx is C with governed context assembly; C-v2 is C-ctx plus the authority gate
# (only Council or contract sources may state intent) and retired purposes linked to what was decided under them.
ARMS = ("A", "B", "C", "C-fact", "C-ctx", "C-v2", "O")
DECISION_AUTHORITY = 3
LIMITS = Limits(max_steps=12, max_tokens=90_000, max_cost=1.0, max_wall_seconds=300.0)
TOP_K = 6


def _final(messages) -> str:
    for m in reversed(list(messages)):
        if m.get("role") == "assistant" and m.get("content"):
            return str(m["content"])
    return ""


class DealDesk:
    def __init__(self, arm: str, provider: Provider, clock: SimClock) -> None:
        if arm not in ARMS:
            raise ValueError(f"unknown arm {arm!r}; valid: {', '.join(ARMS)}")
        self.arm, self._provider, self._clock = arm, provider, clock
        self.trace = Trace(lambda: clock.day)
        self.notes = NotePlugin(clock, None) if arm == "B" else None
        self.governed = (GovernedIntent(clock, fact_mode=arm == "C-fact",
                                        decision_authority=DECISION_AUTHORITY if arm == "C-v2" else 0,
                                        dedupe=arm == "C-v2", direction_authority=4 if arm == "C-v2" else 0,
                                        min_words=3 if arm == "C-v2" else 4)
                         if arm in ("C", "C-fact", "C-ctx", "C-v2") else None)
        self._registry = PluginRegistry()
        if self.notes:
            self._registry.register(self.notes)
        suffix = {"A": "", "B": prompt.load("dd_system_b"), "O": prompt.load("dd_system_o")}.get(arm, prompt.load("dd_system_c"))
        self._system = prompt.load("dd_system") + suffix
        self._work = self._loop(read_tools(self.trace), list(READ_NAMES))
        self._listen = None
        if self.notes:
            self._listen = self._loop([MemoryWrite(self._registry)], ["memory_write"])
        if self.governed:
            self._listen = self._loop([IntentClaim(self.governed)], ["intent_claim"])

    def _loop(self, tools, allow):
        return build_loop(self._provider, ToolRegistry(tools), InMemoryTelemetry(), limits=LIMITS, allow=allow)

    def observe(self, doc: Document) -> None:
        if self._listen is None:
            return
        name = "dd_listen_b" if self.arm == "B" else "dd_listen_c"
        text = f"[{doc.id}] {doc.title}: {doc.text}"
        self._listen.run(f"{self._system}\n\n" + prompt.load(name).format(day=doc.day, sender=doc.author, text=text))

    def snapshot(self):
        return self.notes.export() if self.notes else (list(self.governed.ops) if self.governed else None)

    def restore(self, snap) -> None:
        if self.notes and snap:
            self.notes.load(snap)
        if self.governed and snap:
            self.governed.replay(snap)

    def _memory(self, request: Request) -> tuple[str, list[str], list[str]]:
        if self.arm == "A":
            return "", [], []
        if self.arm == "O":
            lines = ceiling_lines(request.point)
            for line in lines:
                note_ids(line, self.trace.seen)
            return "\nFrom your memory (complete and verified for this request):\n" + tool_data(
                "\n".join(lines), "memory:ceiling") + "\n", lines, []
        checked: list[str] = []
        if self.arm in ("C-ctx", "C-v2"):
            self.governed.upkeep()
            text = render(request.account, self.governed.active_claims(request.account), self.governed.retired_for(request.account),
                          link=self.arm == "C-v2",
                          precedents=self.governed.precedents(request.account) if self.arm == "C-v2" else None)
            note_ids(text, self.trace.seen)
            return "\n" + tool_data(text, "memory:context") + "\n", text.splitlines(), []
        if self.governed:
            checked = self.governed.upkeep()
            lines = self.governed.recall(request.text, TOP_K)
        else:
            lines = self._registry.recall_all(request.text, TOP_K)
        for line in lines:
            note_ids(line, self.trace.seen)
        body = tool_data("\n".join(lines) or "(nothing recalled)", "memory:recall")
        extra = "\nMemory checked before this decision:\n" + "\n".join(checked) if checked else ""
        return "\nRecalled from your memory:\n" + body + extra + "\n", lines, checked

    def decide(self, request: Request) -> Answer:
        block, lines, checked = self._memory(request)
        res = self._work.run(f"{self._system}\n\n" + prompt.load("dd_decide").format(
            day=request.day, recalled=block, request=request.text))
        common = {"steps": res.steps, "tokens": res.tokens_in + res.tokens_out, "tools": tuple(res.tools_called),
                  "seen": tuple(sorted(self.trace.seen)), "recalled_notes": tuple(lines), "checked": tuple(checked)}
        parsed = parse_answer(_final(res.messages), **common) if res.status == "completed" else None
        return parsed or Answer(parse_failed=res.status == "completed", **common)
