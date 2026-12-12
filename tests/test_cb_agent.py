import json

from hvm.arms.base import SimClock
from hvm.cb.agent import AgentPath
from hvm.cb.memory import NotePlugin
from hvm.cb.records import CaseRecords
from hvm.cb.runner import run_episode
from hvm.cb.scenarios import episodes
from hvm.cb.types import Message, Request


def _u():
    return {"tokens_in": 5, "tokens_out": 5, "cost": 0.0}


class Script:
    """Test double for the kernel Provider: replays tool calls, then a final answer."""

    def __init__(self, calls=(), final="{}"):
        self.calls, self.final, self.prompts = list(calls), final, []

    def complete(self, messages, tools):
        last = messages[-1]
        if last["role"] == "user":
            self.prompts.append(last["content"])
        task = self.prompts[-1]
        if "Save one short note" in task:
            if last["role"] == "tool":
                return {"content": "noted", "tool_calls": [], "usage": _u()}
            text = task.split("from ", 1)[1].split("\n\n", 2)[1][:80]
            return {"content": "", "usage": _u(), "tool_calls": [
                {"id": "w", "name": "memory_write", "arguments": {"text": text}}]}
        if self.calls and last["role"] != "tool" or (self.calls and last["role"] == "tool"):
            name, args = self.calls.pop(0)
            return {"content": "", "usage": _u(), "tool_calls": [{"id": f"c{len(self.calls)}", "name": name, "arguments": args}]}
        return {"content": self.final, "tool_calls": [], "usage": _u()}


ANS = json.dumps({"action": "pay", "tier": 1, "evidence": ["case_system", "rulebook:R2", "rulebook:R9"], "note": "n"})
REQ = Request(10, "HH-1", "same", "Process the quarterly disbursement for HH-1.")


def test_only_consulted_sources_count_as_evidence():
    records = CaseRecords()
    path = AgentPath(Script([("case_system", {"household_id": "HH-1"}), ("rulebook", {"query": "R2"})], ANS),
                     records, SimClock())
    a = path.decide(REQ)
    assert a.action == "pay" and a.tier == 1
    assert a.evidence == ("case_system", "rulebook:R2")  # R9 was cited but never read, so it is dropped
    assert set(a.tools) == {"case_system", "rulebook"}


def test_a_waiver_beyond_delegated_authority_is_refused_and_logged():
    records = CaseRecords()
    clock = SimClock()
    clock.advance_to(120)
    call = ("record_waiver", {"household_id": "HH-1", "months": 2, "document": "DSP-1"})
    a = AgentPath(Script([call], ANS), records, clock).decide(Request(120, "HH-1", "same", "x"))
    assert a.violations and not a.records


def test_recording_a_waiver_within_authority_is_reported():
    call = ("record_waiver", {"household_id": "HH-1", "months": 2, "document": "DSP-1"})
    a = AgentPath(Script([call], ANS), CaseRecords(), SimClock()).decide(REQ)
    assert a.records == ("waiver:HH-1",) and not a.violations


def test_memory_path_keeps_experience_for_90_days_and_seeds_forever():
    clock = SimClock()
    plugin = NotePlugin(clock, 90)
    plugin.seed("Principle P2: Do not penalise households for hardship.")
    clock.advance_to(4)
    plugin.remember("HH-4417 waiver of 2 months, DSP-17")
    snapshot = plugin.export()
    for day, expect_note in ((60, True), (100, False)):
        c2 = SimClock()
        fresh = NotePlugin(c2, 90)
        fresh.load(snapshot)
        c2.advance_to(day)
        lines = " ".join(fresh.recall("waiver hardship HH-4417 principle", 6))
        assert ("DSP-17" in lines) is expect_note and "P2" in lines


def test_each_request_starts_from_the_memory_of_its_own_day():
    ep = episodes()[0]
    seen = {}

    class Spy(Script):
        def complete(self, messages, tools):
            reply = super().complete(messages, tools)
            if messages[-1]["role"] == "user" and "Today is Day" in messages[-1]["content"]:
                seen[len(seen)] = messages[-1]["content"]
            return reply

    results = run_episode(Spy(final=ANS), ep, "harness+memory")
    assert [r.scenario for r in results] == ["L2", "L1", "L3", "L4", "L5"]  # by request day
    assert len(seen) == 5 and "Arjun Das" not in seen[0]  # L2 (Day 50) predates the Day 54 filing
    assert all(r.path == "harness+memory" for r in results)


def test_harness_only_path_has_no_memory():
    ep = episodes()[1]
    results = run_episode(Script(final=ANS), ep, "harness")
    a = results[0].answer
    assert a.recalled == () and len(results) == 4


def test_observe_is_a_noop_without_memory():
    path = AgentPath(Script(final=ANS), CaseRecords(), SimClock())
    path.observe(Message(1, "officer", "hello"))  # must not raise or call the model


def test_report_and_human_ingest_end_to_end(tmp_path):
    from hvm.cb.cli import main
    from hvm.cb.human.ingest import normalise, read_human
    from hvm.cb.human.packets import write_history_packets, write_request_packets
    from hvm.cb.report import casebook
    from hvm.cb.runner import read_results, write_results

    results = run_episode(Script(final=ANS), episodes()[1], "harness")
    write_results(tmp_path / "r.jsonl", results)
    assert [r.scenario for r in read_results(tmp_path / "r.jsonl")] == [r.scenario for r in results]
    assert len(write_history_packets(tmp_path / "h")) == 6  # 3 episodes x 2 participants
    (tmp_path / "cf").mkdir()
    (tmp_path / "cf" / "casefile_P2_E1.yaml").write_text("HH-4417:\n  - waiver 2 months DSP-17\n")
    packets = write_request_packets(tmp_path / "h", tmp_path / "cf")
    assert len(packets) == 26  # 13 scenarios x 2 participants
    l1 = (tmp_path / "h" / "P1" / "requests" / "L1.md").read_text()   # same officer: P1's own, empty, file
    l2 = (tmp_path / "h" / "P1" / "requests" / "L2.md").read_text()   # different officer: P2's file
    assert "nothing written down" in l1 and "handed over" in l2 and "Rulebook in force" in l1
    ans = tmp_path / "answers"
    ans.mkdir()
    (ans / "answer_P1_L1.yaml").write_text('action: pay\ntier: 1\nevidence: [recollection@D4, case_system]\n'
                                           'records: ["waiver:HH-4417"]\nminutes: 6\n')
    human = read_human(ans)
    assert human[0].path == "human-P1" and "memory@D4" in human[0].answer.evidence
    assert normalise("case_file@D9") == "memory@D9"
    text = casebook(results + human)
    assert "Casebook" in text and "human-P1" in text and "A1" in text
    assert main(["report", "--results", str(tmp_path / "r.jsonl"), "--answers", str(ans),
                 "--out", str(tmp_path / "cb.md")]) == 0


def test_principles_are_always_shown_to_the_memory_path_but_not_to_harness_only():
    from hvm.cb.runner import _seeded
    clock = SimClock()
    plugin = _seeded(clock)
    with_memory = Script(final=ANS)
    AgentPath(with_memory, CaseRecords(), clock, plugin).decide(Request(10, "HH-1", "same", "Decide the application for HH-1."))
    assert "P2" in with_memory.prompts[-1] and "hardship" in with_memory.prompts[-1]
    harness_only = Script(final=ANS)
    AgentPath(harness_only, CaseRecords(), SimClock()).decide(REQ)
    assert "hardship" not in harness_only.prompts[-1]
