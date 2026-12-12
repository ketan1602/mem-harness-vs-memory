"""An agent arm for case v3 in the kernel loop: A (tools only), C (governed signal memory), O (ceiling diagnostic).

All arms share the loop, the read tools, the research tool, the default-deny policy and the answer schema. Only the memory differs.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar

from harness_core.kernel.contracts import RiskTier
from harness_core.kernel.loop import Limits, build_loop
from harness_core.kernel.loop.untrusted import tool_data
from harness_core.kernel.protocols import Provider
from harness_core.kernel.tools import ToolRegistry
from harness_core.kernel.tools.base import SchemaTool
from harness_core.kernel.tools.errors import ToolError
from harness_core.kernel.trace import InMemoryTelemetry

from hvm.arms.base import SimClock
from hvm.decider import prompt
from hvm.dv.calibrated import CalibratedMemory
from hvm.dv.memory import SignalMemory
from hvm.dv.parse import parse_answer
from hvm.dv.tools import ID_RE, READ_NAMES, KeptResearch, Trace, read_tools
from hvm.dv.track import calibrated_premises, director_summary, intro_summary
from hvm.dv.types import AccountCase, Answer, Doc
from hvm.dv.world import World

ARMS = ("A", "C", "O")  # O is a diagnostic, not a study arm
LIMITS = Limits(max_steps=14, max_tokens=90_000, max_cost=1.0, max_wall_seconds=300.0)


class SaveSignal(SchemaTool):
    name, risk = "save_signal", RiskTier.REVERSIBLE_WRITE
    description = ("Save one lasting fact about a customer to memory: the id of the item, a verbatim excerpt of at least three "
                   "words, and, if it reverses or updates an earlier item you hold, that item's id.")
    parameters: ClassVar[dict] = {
        "type": "object", "additionalProperties": False, "required": ["id", "excerpt"],
        "properties": {"id": {"type": "string"}, "excerpt": {"type": "string", "minLength": 1}, "supersedes": {"type": "string"}}}

    def __init__(self, memory: SignalMemory, **kw: Any) -> None:
        super().__init__(**kw)
        self._memory = memory

    def execute(self, arguments: Mapping[str, Any]) -> str:
        out = self._memory.write_signal(arguments["id"].strip(), arguments["excerpt"], str(arguments.get("supersedes") or "").strip())
        if out.startswith("rejected"):
            raise ToolError(out)
        return out


def ceiling_lines(world: World, case: AccountCase) -> list[str]:
    """What a perfect memory would hold: every item about the account (own records and public), minus the ones reversed."""
    gone = {d.supersedes for d in case.docs if d.supersedes}
    lines = [f"{d.id} ({d.system}, Day {d.day}): {d.text}" for d in (*case.docs, *case.outcomes) if d.id not in gone and d.cue != "noise"]
    texts = [d.text for d in case.outcomes]
    raw = next((d.value for d in case.docs if d.cue == "risk_d"), None)
    return lines + [s for s in (director_summary(texts, case.director), intro_summary(texts)) if s] + calibrated_premises(texts, texts, case.director, raw)


def _final(messages: list[dict]) -> str:
    return next((str(m["content"]) for m in reversed(messages) if m.get("role") == "assistant" and m.get("content")), "")


class Lens:
    def __init__(self, arm: str, provider: Provider, world: World, clock: SimClock) -> None:
        if arm not in ARMS:
            raise ValueError(f"unknown arm {arm!r}; valid: {', '.join(ARMS)}")
        self.arm, self._provider, self._world, self._clock = arm, provider, world, clock
        self.memory = (CalibratedMemory if world.outcomes else SignalMemory)(world, clock) if arm == "C" else None
        self.listen_tokens, self.listen_items = 0, 0  # the cost of building memory, counted for the run
        suffix = {"A": "", "C": prompt.load("dv_system_c"), "O": prompt.load("dv_system_o")}[arm]
        self._system = prompt.load("dv_system_outcomes" if world.outcomes else "dv_system") + suffix

    def _loop(self, tools, allow):
        return build_loop(self._provider, ToolRegistry(tools), InMemoryTelemetry(), limits=LIMITS, allow=allow)

    def observe(self, doc: Doc) -> None:
        if self.memory is None:
            return
        subject = self._world.subject_of(doc)
        picture = self.memory.render(subject) if subject else ""
        listen = self._loop([SaveSignal(self.memory)], ["save_signal"])
        res = listen.run(f"{self._system}\n\n" + prompt.load("dv_listen").format(
            day=doc.day, system=doc.system, sender=doc.author, id=doc.id, title=doc.title, text=doc.text, picture=picture))
        self.listen_tokens += res.tokens_in + res.tokens_out
        self.listen_items += 1

    def _memory_block(self, case: AccountCase, trace: Trace) -> tuple[str, list[str]]:
        if self.arm == "A":
            return "", []
        lines = (self.memory.render_case(case).splitlines() if self.arm == "C"
                 else ["Complete picture:", *ceiling_lines(self._world, case)])
        text = "\n".join(lines)
        trace.seen.update(i for i in ID_RE.findall(text) if i in self._world.by_id)
        return "\n" + tool_data(text, "memory:picture") + "\n", lines

    def decide(self, case: AccountCase) -> Answer:
        trace = Trace(case.day)
        block, _ = self._memory_block(case, trace)
        tools = read_tools(self._world, trace)
        if self.memory:  # what research finds is kept automatically, and anything else can be kept with save_signal
            tools = [KeptResearch(self._world, trace, self.memory) if t.name == "research" else t for t in tools] + [SaveSignal(self.memory)]
        work = self._loop(tools, [*READ_NAMES, *(["save_signal"] if self.memory else [])])
        res = work.run(f"{self._system}\n\n" + prompt.load("dv_decide").format(day=case.day, memory=block, request=case.request))
        common = {"tools": tuple(res.tools_called), "tokens": res.tokens_in + res.tokens_out}
        parsed = parse_answer(_final(res.messages), **common) if res.status == "completed" else None
        if parsed:
            return parsed
        why = f"status {res.status} ({res.stop_reason}); last message: {_final(res.messages)[:300]!r}"  # kept so a missing answer can be explained
        return Answer(parse_failed=True, reasoning=why, **common)  # no answer is never a decision
