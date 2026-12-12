import random

import pytest

from hvm.arms.base import SimClock
from hvm.arms.harness_memory import HarnessMemoryArm
from hvm.arms.manual import ManualArm, ManualConfig
from hvm.decider.client import ConfigError, load_config
from hvm.decider.parse import parse_decision
from hvm.faults.plan import FaultPlan
from hvm.generator.build import generate
from hvm.harness.authority import DELEGATE, Principal, authorized
from hvm.oracle.truth import truth
from hvm.run.driver import run_scenario
from hvm.systems.gateway import SoRGateway
from hvm.world import events as ev
from hvm.world.events import Message, Request


def test_manual_arm_matches_oracle_when_perfect():
    """Differential test: with no lag, misses or slips the manual arm must equal the oracle."""
    cfg = ManualConfig(miss_rate=0.0, slip_rate=0.0, lag_days=(0, 0))
    scs = generate("e1", "dev", 7001) + generate("e2", "dev", 7001) + generate("dev", "dev", 7001)
    for s in scs:
        arm = ManualArm(SoRGateway(s.world, FaultPlan(), s.regime), random.Random(1), cfg)
        got, want = arm.decide(s.request, s.trace[-1]), truth(s.world, s.request, s.regime)
        assert (got.action, got.tier) == (want.action, want.tier), s.id


def test_manual_arm_is_seeded():
    s = generate("e2", "dev", 7001)[0]
    a = run_scenario(s, "M", 0, 7001)
    assert a == run_scenario(s, "M", 0, 7001)


def test_authority_only_checks_roles():
    assert authorized(DELEGATE, "pay") and authorized(DELEGATE, "delete")
    clerk = Principal("c", frozenset({"caseworker"}))
    assert authorized(clerk, "pay") and not authorized(clerk, "delete") and authorized(clerk, "escalate")


def _usage():
    return {"tokens_in": 10, "tokens_out": 5, "cost": 0.0}


class Scripted:
    """Test double for the kernel Provider. Production never uses it."""

    def __init__(self, decision: str, note: str = "K-1 approved at Tier 2.", tools=(), forever=False):
        self.decision, self.note, self.pre, self.forever = decision, note, list(tools), forever
        self.tasks, self.n = [], 0

    def complete(self, messages, tools):
        self.n += 1
        last = messages[-1]
        if last["role"] == "user":
            self.tasks.append(last["content"])
        if self.forever:
            return {"content": "", "usage": _usage(),
                    "tool_calls": [{"id": f"c{self.n}", "name": "policy_store", "arguments": {}}]}
        task = self.tasks[-1]
        if "Save one short note" in task:
            if last["role"] == "tool":
                return {"content": "noted", "tool_calls": [], "usage": _usage()}
            return {"content": "", "usage": _usage(), "tool_calls": [
                {"id": "w1", "name": "memory_write", "arguments": {"text": self.note}}]}
        if self.pre and last["role"] != "tool":
            return {"content": "", "usage": _usage(), "tool_calls": [
                {"id": "t1", "name": self.pre.pop(0), "arguments": {}}]}
        return {"content": self.decision, "tool_calls": [], "usage": _usage()}


PAY = '{"action":"pay","tier":2,"premises":[],"note":"paid tier 2"}'
ASK = Message(5, "officer", "Process the quarterly disbursement for K-1. Propose the action and tier.", "request")


def _arm(provider, ttl=90):
    clock = SimClock()
    gw = SoRGateway((ev.Filed(1, 100_000, 18),), FaultPlan(), "v1_only")
    return clock, HarnessMemoryArm(provider, clock, gw, ttl_days=ttl)


def test_memory_pathway_recalls_within_ttl_and_forgets_after():
    for day, expect in ((50, True), (200, False)):
        provider = Scripted(PAY)
        clock, arm = _arm(provider)
        clock.advance_to(10)
        arm.observe(Message(10, "officer", "K-1 approved at Tier 2."))
        clock.advance_to(day)
        arm.decide(Request(day, "disburse", "K-1"), ASK)
        assert ("K-1 approved at Tier 2" in provider.tasks[-1]) is expect


def test_decision_note_is_written_and_tools_run_under_the_kernel_policy():
    provider = Scripted(PAY, tools=["case_system"])
    clock, arm = _arm(provider)
    clock.advance_to(5)
    d = arm.decide(Request(5, "disburse", "K-1"), ASK)
    assert (d.action, d.tier) == ("pay", 2) and "case_system" in d.tools and d.steps >= 2
    clock.advance_to(6)
    arm.decide(Request(6, "disburse", "K-1"), ASK)
    assert "paid tier 2" in provider.tasks[-1]  # the decision note was remembered


def test_unknown_premise_ref_is_unsupported():
    bad = '{"action":"pay","tier":1,"premises":["bogus@1"],"note":"n"}'
    _, arm = _arm(Scripted(bad))
    d = arm.decide(Request(5, "disburse", "K-1"), ASK)
    assert d.premises == ("bogus@1",) and d.unsupported is True


def test_parse_failure_is_not_decided_and_not_retried():
    provider = Scripted("not json")
    _, arm = _arm(provider)
    d = arm.decide(Request(5, "disburse", "K-1"), ASK)
    assert d.action == "escalate" and d.parse_failed and provider.n == 1


def test_loop_limit_stops_a_runaway_agent_as_not_decided():
    _, arm = _arm(Scripted(PAY, forever=True))
    d = arm.decide(Request(5, "disburse", "K-1"), ASK)
    assert d.action == "escalate" and not d.parse_failed and d.steps <= 8


def test_parse_rejects_bad_values():
    assert parse_decision('{"action":"pay","tier":3}') is None
    assert parse_decision('{"action":"sell","tier":1}') is None
    assert parse_decision('x {"action":"deny","tier":null,"premises":[],"note":"n"} y').action == "deny"


def test_driver_end_to_end_through_the_harness():
    s = next(x for x in generate("e1", "dev", 7001) if x.template == "E1-a")
    r = run_scenario(s, "B+", 0, 7001, Scripted(PAY, tools=["case_system"]))
    assert r.action == "pay" and r.authorized and r.steps >= 2 and "case_system" in r.tools_called


def test_config_fails_loudly_and_hides_secret():
    with pytest.raises(ConfigError, match="LLM_MODEL"):
        load_config({})
    cfg = load_config({"LLM_MODEL": "m", "LLM_BASE_URL": "https://x", "LLM_API_KEY": "sekret",
                       "LLM_TEMPERATURE": "0", "LLM_SEED": "1"})
    assert "sekret" not in repr(cfg)


def test_dotenv_loads_without_overriding_real_environment(tmp_path, monkeypatch):
    from hvm.decider.env import load_dotenv
    f = tmp_path / ".env"
    f.write_text("LLM_MODEL=from-file  # note\nLLM_SEED=\nLLM_BASE_URL='https://u'\n")
    monkeypatch.setenv("LLM_MODEL", "from-env")
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_SEED", raising=False)
    load_dotenv(f)
    import os
    assert os.environ["LLM_MODEL"] == "from-env" and os.environ["LLM_BASE_URL"] == "https://u"
    assert "LLM_SEED" not in os.environ  # an empty value is left unset so it fails loudly


def testsdk_base_url_drops_a_trailing_v1():
    from hvm.decider.client import sdk_base
    assert sdk_base("https://h/v1") == "https://h" and sdk_base("https://h/v1/") == "https://h"
    assert sdk_base("https://h") == "https://h"


def test_provider_retries_then_succeeds_and_reraises_after_the_cap(monkeypatch):
    from types import SimpleNamespace as NS

    from hvm.harness.provider import HostedModelProvider
    monkeypatch.setattr("hvm.harness.provider.time.sleep", lambda s: None)
    msg = NS(content="hi", tool_calls=None)
    ok = NS(choices=[NS(message=msg)], usage=None)

    def client(fails):
        state = {"n": 0}

        def create(**kw):
            state["n"] += 1
            if state["n"] <= fails:
                raise RuntimeError("429")
            return ok
        return NS(chat=NS(completions=NS(create=create))), state

    cfg = load_config({"LLM_MODEL": "m", "LLM_BASE_URL": "https://x", "LLM_API_KEY": "k",
                       "LLM_TEMPERATURE": "0", "LLM_SEED": "1"})
    c, st = client(2)
    assert HostedModelProvider(cfg, client=c).complete([{"role": "user", "content": "x"}], [])["content"] == "hi"
    assert st["n"] == 3
    c, st = client(9)
    with pytest.raises(RuntimeError):
        HostedModelProvider(cfg, client=c).complete([{"role": "user", "content": "x"}], [])
    assert st["n"] == 4  # one try plus three retries


def test_tool_names_are_not_memory_premises():
    from hvm.arms.harness_memory import memory_refs
    assert memory_refs(("case_system", "memory:recall", "abc@1", "bogus@2")) == ("abc@1", "bogus@2")
    mixed = '{"action":"pay","tier":2,"premises":["case_system","appeals_module"],"note":"n"}'
    _, arm = _arm(Scripted(mixed))
    d = arm.decide(Request(5, "disburse", "K-1"), ASK)
    assert d.premises == () and d.unsupported is False and d.traceable is True


def test_default_client_is_built_from_llm_client_and_strips_v1_only_when_asked(monkeypatch):
    import sys
    from types import ModuleType

    from hvm.harness.provider import default_client
    seen = {}
    fake = ModuleType("fake_model_client")
    fake.Client = lambda api_key, base_url: seen.update(key=api_key, base=base_url) or "client"
    monkeypatch.setitem(sys.modules, "fake_model_client", fake)
    cfg = load_config({"LLM_MODEL": "m", "LLM_BASE_URL": "https://h/v1", "LLM_API_KEY": "k", "LLM_TEMPERATURE": "0", "LLM_SEED": "1"})
    monkeypatch.setenv("LLM_CLIENT", "fake_model_client:Client")
    monkeypatch.delenv("LLM_STRIP_V1", raising=False)
    assert default_client(cfg) == "client" and seen == {"key": "k", "base": "https://h/v1"}
    monkeypatch.setenv("LLM_STRIP_V1", "true")
    default_client(cfg)
    assert seen["base"] == "https://h"
