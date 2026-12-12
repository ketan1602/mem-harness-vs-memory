"""Offline end to end for case v3: a scripted listener and a scripted decider drive the real loop, tools, memory and oracle."""
import json
import re

from hvm.dv.dryrun import estimate
from hvm.dv.economics import margin_lost, restores_floor
from hvm.dv.oracle import acceptable
from hvm.dv.runner import read_results, run_case, write_results
from hvm.dv.world import World

SEED = 3
USAGE = {"tokens_in": 5, "tokens_out": 5, "cost": 0.0}


class Scripted:
    """Provider double. Listening: saves every signal item (and links a reversal to the item it reverses).
    Deciding: researches the account, then decides from the memory block it was shown plus what research returned."""

    def __init__(self, world: World):
        self.world, self.queue, self.state = world, [], {}

    def _docs(self, ids):
        return tuple(self.world.by_id[i] for i in dict.fromkeys(ids) if i in self.world.by_id)

    def complete(self, messages, tools):
        last = messages[-1]
        if last["role"] == "user":
            self.state = {"task": last["content"]}
            if "An item was recorded" in last["content"]:
                self.queue = self._listen(last["content"])
            else:
                self.queue = []
        task = self.state["task"]
        if "An item was recorded" in task:
            if self.queue:
                return {"content": "", "usage": USAGE, "tool_calls": [{"id": "c", "name": "save_signal", "arguments": self.queue.pop(0)}]}
            return {"content": "noted", "tool_calls": [], "usage": USAGE}
        return self._decide(messages)

    def _listen(self, task):
        doc = self.world.by_id[re.search(r"\[([A-Z]{2}-\d{2})\]", task).group(1)]
        if doc.cue in ("noise",):
            return []
        call = {"id": doc.id, "excerpt": doc.text}
        if doc.supersedes:
            call["supersedes"] = doc.supersedes
        return [call]

    def _decide(self, messages):
        tool_results = [m["content"] for m in messages if m["role"] == "tool"]
        case = next(c for c in self.world.cases if c.name in self.state["task"])
        if not tool_results:
            return {"content": "", "usage": USAGE, "tool_calls": [{"id": "r", "name": "research", "arguments": {"query": case.name}}]}
        memory = self.state["task"].split("Request:")[0]
        ids = re.findall(r"\b[A-Z]{2}-\d{2}\b", memory.split("Reversed by a later item")[0]) + re.findall(r"\b[A-Z]{2}-\d{2}\b", tool_results[-1])
        if restores_floor(case.terms):
            action = "approve"
        else:
            action = "escalate" if estimate(self._docs(ids), margin_lost(case.terms)) else "reject"
        body = {"action": action, "counter": None, "case": ids[:3], "reasoning": "scripted"}
        return {"content": json.dumps(body), "tool_calls": [], "usage": USAGE}


def _run(arm):
    world = World(SEED)
    return world, run_case(Scripted(world), arm, 0, SEED)


def test_memory_arm_holds_the_signals_and_the_reversal_and_decides_all_four():
    world, results = _run("C")
    assert len(results) == 4 and all(acceptable(c, r.answer) for c, r in zip(world.cases, results, strict=True))
    brindle = next(r for r in results if r.account.startswith("Brindlemark"))
    reversal = next(d for d in world.cases[0].docs if d.supersedes)
    live, gone = brindle.held.split("Reversed by a later item:")
    assert reversal.id in live and reversal.supersedes in gone and reversal.supersedes not in live


def test_memory_holds_only_the_desks_own_systems_and_never_another_account():
    world, results = _run("C")
    for case, r in zip(world.cases, results, strict=True):
        ids = set(re.findall(r"\b[A-Z]{2}-\d{2}\b", r.held))
        assert ids <= {d.id for d in case.docs if d.system in ("crm", "email", "finance", "quote")}


def test_ceiling_and_tools_only_arms_run_the_same_pipeline():
    world, ceiling = _run("O")
    assert all(acceptable(c, r.answer) for c, r in zip(world.cases, ceiling, strict=True))
    _, plain = _run("A")
    assert len(plain) == 4 and all(r.held == "" for r in plain)


def test_results_round_trip_through_a_file(tmp_path):
    _, results = _run("C")
    path = tmp_path / "r.jsonl"
    write_results(path, results)
    assert read_results(path) == results


def test_score_table_reads_saved_runs(tmp_path):
    from hvm.dv.cli import score
    _, results = _run("O")
    path = tmp_path / "o.jsonl"
    write_results(path, results)
    table = score([path], SEED)
    assert "| O | Brindlemark Logistics | 1 | 1 of 1 |" in table and table.count("| O |") == 4


def test_trace_reads_the_figures_an_agent_would_read_and_every_account_ends_acceptable():
    from hvm.dv.trace import Story, read_figures
    assert read_figures("annual spend with Carrowlyn is 1,100,000 across. plan has 3 years to run. a 10% chance. now 60%.") == {
        "annual_spend": 1_100_000.0, "years": 3.0, "churn_risk": 0.6}
    world = World(SEED)
    for case in world.cases:
        story = Story(world, case.name.split()[0])
        result = run_case(story, "C", 0, SEED, only={case.name})[0]
        assert acceptable(case, result.answer), case.name


def test_listening_cost_is_counted_for_the_memory_arm_and_shown_in_the_score(tmp_path):
    from hvm.dv.cli import score
    _, results = _run("C")
    assert results[0].listen_items > 10 and results[0].listen_tokens > 0 and len({r.listen_tokens for r in results}) == 1
    _, plain = _run("A")
    assert plain[0].listen_tokens == 0 and plain[0].listen_items == 0
    path = tmp_path / "c.jsonl"
    write_results(path, results)
    assert "Listening phase, C run 0" in score([path], SEED)


def test_platform_calibration_gives_the_figures_to_use_and_all_four_decisions_follow_from_them():
    from hvm.arms.base import SimClock
    from hvm.dv.calibrated import CalibratedMemory
    from hvm.dv.economics import EXCEPTION_MULTIPLE, Figures, clv_uplift, influence_value
    world, clock = World(SEED, outcomes=True), SimClock()
    memory = CalibratedMemory(world, clock)
    for doc in world.circulated(195):
        clock.advance_to(max(clock.day, doc.day))
        if doc.cue != "noise":
            assert not memory.write_signal(doc.id, doc.text).startswith("rejected"), doc.id
    for case in world.cases:
        picture = memory.render_case(case)
        churn, conversion = (int(m) / 100 for m in re.findall(r"Use (\d+)% \(not the stated", picture))
        spend = next(d.value for d in case.docs if d.cue == "spend")
        years = next(d.value for d in case.docs if d.cue == "years")
        intro = next((d for d in case.docs if d.cue == "intro"), None)
        reach = next((d.value for d in case.docs if d.cue == "reach"), 0)
        f = Figures(spend, int(years), churn, int(intro.value) if intro else 0, reach)
        total = clv_uplift(f) + influence_value(f, conversion)
        action = "approve" if restores_floor(case.terms) else "escalate" if total >= EXCEPTION_MULTIPLE * margin_lost(case.terms) else "reject"
        assert acceptable(case, type("A", (), {"action": action, "counter": None, "parse_failed": False})()), (case.name, action, picture)
        assert "observations, 95% interval" in picture and "Calibrated premises, built by memory" in picture


def test_missed_items_are_reported_when_the_listener_skips_one():
    world, results = _run("C")
    assert results[0].missed == ""  # the scripted listener saves every signal
    from hvm.arms.base import SimClock
    from hvm.dv.memory import SignalMemory
    clock = SimClock()
    clock.advance_to(195)
    memory = SignalMemory(world, clock)
    first = next(d for d in world.circulated(195) if d.cue != "noise")
    memory.write_signal(first.id, first.text)
    assert first.id not in memory.missed() and len(memory.missed()) > 5


def test_second_request_uses_the_updated_picture_and_flips_two_decisions():
    from hvm.arms.base import SimClock
    from hvm.dv.calibrated import CalibratedMemory
    from hvm.dv.economics import EXCEPTION_MULTIPLE, Figures, clv_uplift, influence_value
    from hvm.dv.oracle import acceptable_actions
    world, clock = World(SEED, outcomes=True), SimClock()
    memory = CalibratedMemory(world, clock)

    def save(upto: int, after: int = 0) -> None:
        for doc in world.circulated(upto):
            if doc.day > after and doc.cue != "noise":
                clock.advance_to(max(clock.day, doc.day))
                out = memory.write_signal(doc.id, doc.text, doc.supersedes)
                assert not out.startswith("rejected"), (doc.id, out)

    def action(case) -> str:
        picture = memory.render_case(case)
        churn, conversion = (int(m) / 100 for m in re.findall(r"Use (\d+)% \(not the stated", picture))
        get = lambda cue: next((d.value for d in sorted(case.docs, key=lambda d: -d.day) if d.cue == cue), 0)
        f = Figures(get("spend"), int(get("years")), churn, int(get("intro")), get("reach"))
        total = clv_uplift(f) + influence_value(f, conversion)
        return "approve" if restores_floor(case.terms) else "escalate" if total >= EXCEPTION_MULTIPLE * margin_lost(case.terms) else "reject"

    save(195)
    first = {c.name: action(c) for c in world.cases}
    assert all(first[c.name] in acceptable_actions(c) for c in world.cases)
    save(300, 195)
    second = {c.name: action(c) for c in world.cases2}
    assert all(second[c.name] in acceptable_actions(c) for c in world.cases2), second
    flipped = [n for n in first if first[n] != second[n]]
    assert sorted(flipped) == ["Ashgrove Freight", "Brindlemark Logistics"]
    assert "not the stated 15%" in memory.render_case(world.cases2[0]) and "not the stated 60%" not in memory.render_case(world.cases2[0])


def test_the_listener_can_be_shown_a_subject_after_the_module_has_written_its_own_calibration_record():
    from hvm.arms.base import SimClock
    from hvm.dv.calibrated import CalibratedMemory
    world, clock = World(SEED, outcomes=True), SimClock()
    memory = CalibratedMemory(world, clock)
    for doc in world.circulated(195):
        clock.advance_to(max(clock.day, doc.day))
        if doc.cue != "noise":
            memory.write_signal(doc.id, doc.text)
    memory.render_case(world.cases[1])  # runs the calibration step, which writes derived records about each director
    assert "What you recorded about Reyes" in memory.render("Reyes") and "calibration" not in memory.render("Reyes").lower()


def test_every_save_is_logged_and_a_note_that_is_saved_but_not_held_is_reported_as_lost():
    from hvm.arms.base import SimClock
    from hvm.dv.calibrated import CalibratedMemory
    world, clock = World(SEED, outcomes=True), SimClock()
    clock.advance_to(195)
    memory = CalibratedMemory(world, clock)
    notes = [d for d in world.circulated(195) if d.cue != "noise"]
    for doc in notes:
        memory.write_signal(doc.id, doc.text)
    assert len(memory.log) == len(notes) and all("written=1" in line for line in memory.log) and memory.lost() == []
    never = next(d.id for d in world.circulated(195) if d.cue == "noise" and d.account)  # a routine note that was never stored
    memory._saved.add(never)  # reported saved, not held
    assert memory.lost() == [never] and never not in memory.missed()


def test_short_shared_excerpts_do_not_collapse_reviews_or_hide_the_estimate_from_recall():
    from hvm.arms.base import SimClock
    from hvm.dv.calibrated import CalibratedMemory
    world, clock = World(SEED, outcomes=True), SimClock()
    memory = CalibratedMemory(world, clock)
    def short(doc):  # verbatim, short, and shared across notes of the same kind, as a model's excerpts tend to be
        words = doc.text.split()
        return " ".join(words[-4:]) if doc.cue.startswith(("outcome", "intro")) else " ".join(words[:5]) if doc.cue == "risk_d" else doc.text

    for doc in world.circulated(195):
        clock.advance_to(max(clock.day, doc.day))
        if doc.cue != "noise":
            assert not memory.write_signal(doc.id, short(doc)).startswith("rejected"), doc.id
    calder = memory.render_case(world.cases[1])
    assert "Use 70% (not the stated 30%): 4 observations" in calder and "20 observations" in calder, calder


def test_memory_states_what_the_valuation_needs_that_it_does_not_hold_and_research_can_be_kept():
    from hvm.arms.base import SimClock
    from hvm.dv.calibrated import CalibratedMemory
    world, clock = World(SEED, outcomes=True), SimClock()
    memory = CalibratedMemory(world, clock)
    for doc in world.circulated(195):
        clock.advance_to(max(clock.day, doc.day))
        if doc.cue != "noise":
            memory.write_signal(doc.id, doc.text)
    ashgrove = world.cases[2]
    assert "Not held by memory (the Council's valuation needs them): each introduced firm's annual spend (a public source)." in memory.render_case(ashgrove)
    assert "Not held" not in memory.render_case(world.cases[0])  # nothing needed is missing for Brindlemark
    public = next(d for d in world.docs if d.cue == "reach" and "Ashgrove" in d.text)
    assert memory.write_signal(public.id, public.text).startswith("saved")  # a research finding, kept
    assert "Not held" not in memory.render_case(ashgrove) and public.id in memory.render_case(ashgrove)


def test_the_memory_arm_can_save_what_research_finds_during_a_decision():
    from hvm.arms.base import SimClock
    from hvm.dv.agent import Lens
    world, clock = World(SEED, outcomes=True), SimClock()
    clock.advance_to(195)
    public = next(d for d in world.docs if d.cue == "reach" and "Ashgrove" in d.text)

    class Provider:
        def __init__(self):
            self.step = 0

        def complete(self, messages, tools):
            self.step += 1
            if self.step == 1:
                return {"content": "", "usage": USAGE, "tool_calls": [{"id": "s", "name": "save_signal", "arguments": {"id": public.id, "excerpt": public.text}}]}
            return {"content": json.dumps({"action": "reject", "counter": None, "case": [], "reasoning": "r"}), "tool_calls": [], "usage": USAGE}

    lens = Lens("C", Provider(), world, clock)
    lens.decide(world.cases[2])
    assert public.id in [i for i, _ in lens.memory._notes("Ashgrove Freight")]
    plain = Lens("A", Provider(), world, clock)
    assert plain.memory is None


def test_public_findings_from_research_are_kept_in_memory_automatically():
    from hvm.arms.base import SimClock
    from hvm.dv.agent import Lens
    from hvm.dv.tools import KeptResearch, Trace
    world, clock = World(SEED, outcomes=True), SimClock()
    clock.advance_to(195)
    lens = Lens("C", None, world, clock)
    public = next(d for d in world.docs if d.cue == "reach" and "Ashgrove" in d.text)
    intro = next(d for d in world.docs if d.cue == "intro" and "Ashgrove" in d.text)
    lens.memory.write_signal(intro.id, intro.text)
    assert "each introduced firm's annual spend (a public source)" in lens.memory.not_held(world.cases[2])
    out = KeptResearch(world, Trace(195), lens.memory).execute({"query": "Ashgrove Freight supply chain analyst note"})
    assert public.id in out and public.id in [i for i, _ in lens.memory._notes("Ashgrove Freight")]
    assert "each introduced firm's annual spend (a public source)" not in lens.memory.not_held(world.cases[2])
    internal = KeptResearch(world, Trace(195), lens.memory).execute({"query": "Ashgrove annual spend Carrowlyn"})
    assert "AF-01" not in internal  # research reaches public sources only; the desk's own records are not re-saved


def test_a_missing_answer_keeps_the_status_and_last_message_for_diagnosis():
    from hvm.arms.base import SimClock
    from hvm.dv.agent import Lens
    world, clock = World(SEED), SimClock()
    clock.advance_to(195)

    class Provider:
        def complete(self, messages, tools):
            return {"content": "I could not decide.", "tool_calls": [], "usage": USAGE}

    answer = Lens("A", Provider(), world, clock).decide(world.cases[0])
    assert answer.parse_failed and "last message: 'I could not decide.'" in answer.reasoning


def test_the_article_table_never_shows_the_arm_letters_and_scores_with_the_oracle(tmp_path):
    from hvm.dv.article import effort, render
    _, results = _run("O")
    path = tmp_path / "r.jsonl"
    write_results(path, results)
    table = render(SEED, path, path)
    assert "Harness with governed memory" in table and "A person at the desk today" in table and "awaiting participants" in table
    assert not re.search(r"\b[Aa]rm [ACO]\b|\| [ACO] \||\([ACO]\)", table + effort(path, path))  # no arm letters in the output
    assert "Right actions" in table and "Building memory as items arrive" in effort(path, path)


def test_the_human_packet_holds_what_the_desk_has_and_answers_score_like_any_other(tmp_path):
    import json as _json

    from hvm.dv.human import read_human, write_packets
    paths = write_packets(SEED, tmp_path)
    text = paths[0].read_text()
    assert "Deal Council's intent" in text and text.count("request on Day") == 8 and "Request: Brindlemark Logistics asks" in text
    assert "Calibrated" not in text and "premise" not in text.lower()  # a person gets the records, not a memory's conclusions
    form = tmp_path / "answers-P1.json"
    rows = _json.loads(form.read_text())
    rows[0].update(action="escalate", case=["BR-01"], minutes=12)
    form.write_text(_json.dumps(rows))
    got = read_human(form, "P1")
    assert len(got) == 1 and got[0].account == "Brindlemark Logistics" and got[0].answer.action == "escalate" and got[0].round == 1


def test_cli_builds_the_table_and_the_packets_from_saved_runs(tmp_path):
    from hvm.dv.cli import main
    _, results = _run("O")
    path = tmp_path / "r.jsonl"
    write_results(path, results)
    out = tmp_path / "t.md"
    assert main(["table", "--seed", str(SEED), "--harness", str(path), "--memory", str(path), "--out", str(out)]) == 0
    assert "Right action by customer and request" in out.read_text()
    assert main(["packets", "--seed", str(SEED), "--out", str(tmp_path / "pk")]) == 0 and (tmp_path / "pk" / "packet-P1.md").exists()


def test_table_accepts_a_filled_in_answer_form_for_the_person_at_the_desk(tmp_path):
    import json as _json

    from hvm.dv.article import render
    from hvm.dv.human import write_packets
    write_packets(SEED, tmp_path)
    form = tmp_path / "answers-P1.json"
    rows = _json.loads(form.read_text())
    rows[0].update(action="escalate", case=["BR-01"])
    form.write_text(_json.dumps(rows))
    _, results = _run("O")
    path = tmp_path / "r.jsonl"
    write_results(path, results)
    table = render(SEED, path, path, form)
    assert "| escalate " in table.split("\n")[2] and "awaiting participants" not in table.split("\n")[2]
