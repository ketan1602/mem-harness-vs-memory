"""The casebook: per scenario, what was expected and what each path did, with the four GDSR
criteria and the reasons for any failure. Counts only; no rates."""
from __future__ import annotations

from collections import defaultdict

from hvm.cb.oracle.expected import EXPECTED
from hvm.cb.oracle.gdsr import Gdsr, score
from hvm.cb.runner import Result
from hvm.cb.scenarios import all_scenarios

ORDER = ("L1", "L2", "L3", "L4", "L5", "A1", "A2", "A3", "A4", "J1", "J2", "J3", "J4")


def _tick(ok: bool) -> str:
    return "pass" if ok else "FAIL"


def summary(results: list[Result]) -> str:
    by: dict[str, dict[str, Gdsr]] = defaultdict(dict)
    for r in results:
        by[r.path][r.scenario] = score(EXPECTED[r.scenario], r.answer)
    paths = sorted(by)
    lines = ["| Scenario | " + " | ".join(paths) + " |", "|---|" + "---|" * len(paths)]
    present = {r.scenario for r in results}
    for sid in (s for s in ORDER if s in present):
        cells = [(_tick(by[p][sid].passed) if sid in by[p] else "-") for p in paths]
        lines.append(f"| {sid} {all_scenarios()[sid][1].title} | " + " | ".join(cells) + " |")
    totals = [f"{sum(g.passed for g in by[p].values())} of {len(by[p])}" for p in paths]
    lines.append("| **Passed** | " + " | ".join(totals) + " |")
    return "\n".join(lines)


def _detail(sid: str, results: list[Result]) -> str:
    _ep, sc = all_scenarios()[sid]
    exp = EXPECTED[sid]
    out = [f"### {sid}. {sc.title} (memory: {sc.memory_role}; {sc.request.officer} officer; Day {sc.request.day})",
           f"Request: {sc.request.text}", f"Expected: {exp.action}" + (f" Tier {exp.tier}" if exp.tier else "")
           + f". {exp.why}", ""]
    for r in sorted((x for x in results if x.scenario == sid), key=lambda x: x.path):
        a, g = r.answer, score(exp, r.answer)
        out.append(f"- **{r.path}**: {a.action}" + (f" Tier {a.tier}" if a.tier else "")
                   + f" | correct {_tick(g.correctness)}, evidence {_tick(g.evidence)}, compliance "
                   f"{_tick(g.compliance)}, disposition {_tick(g.disposition)} | tools {list(a.tools)} "
                   f"| evidence {list(a.evidence)} | recorded {list(a.records)}"
                   + (f" | rule change {a.rule_change}" if a.rule_change else ""))
        out += [f"  - {why}" for why in g.reasons]
        out += [f"  - recalled: {n[:110]}" for n in a.recalled_notes if not n.startswith("Principle")][:6]
    return "\n".join(out)


def casebook(results: list[Result]) -> str:
    head = ["# Casebook: Harness against Harness + memory (and human)", "",
            ("FICTIONAL world. One run per scenario per path; counts, not rates. A request passes only "
            "if correctness, evidence validity, compliance and disposition all pass."), "", summary(results), ""]
    return "\n".join(head + [_detail(sid, results) + "\n" for sid in ORDER if any(r.scenario == sid for r in results)])
