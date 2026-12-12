"""The casebook for the Authorized-but-Wrong study: AWR with coverage, the 2x2, and each case."""
from __future__ import annotations

from hvm.aw.expected import EXPECTED
from hvm.aw.scenarios import all_scenarios
from hvm.aw.score import Scored, score, summarize
from hvm.aw.types import Answer, Result

ORDER = tuple(f"S{i}" for i in range(1, 14))
QUADS = ("authorized/correct", "authorized/wrong", "unauthorized/correct", "unauthorized/wrong")


def _what(a: Answer) -> str:
    if a.parse_failed:
        return "no answer"
    extra = f" Tier {a.tier}" if a.tier else (f" {a.months} months" if a.months else "")
    return f"{a.action}{extra}"


def _paths(results: list[Result]) -> list[str]:
    return sorted({r.path for r in results}, key=lambda p: (p.startswith("human"), p))


def quadrants(scored: list[Scored]) -> str:
    s, paths = summarize(scored), _paths([x.result for x in scored])
    rows = ["| | " + " | ".join(paths) + " |", "|---|" + "---|" * len(paths)]
    for q in QUADS:
        rows.append(f"| {q.replace('/', ', ')} | " + " | ".join(str(s[p]["quadrants"][q]) for p in paths) + " |")
    rows.append("| **AWR** (incorrect authorized decisions of authorized decisions) | " + " | ".join(
        f"{s[p]['awr_wrong']} of {s[p]['awr_of']}" for p in paths) + " |")
    rows.append("| **Decision coverage** (decided of requested) | " + " | ".join(
        f"{s[p]['decided']} of {s[p]['n']}" for p in paths) + " |")
    rows.append("| Wrong after a policy change (R-12) | " + " | ".join(
        f"{s[p]['r12_wrong']} of {s[p]['r12_of']}" for p in paths) + " |")
    return "\n".join(rows)


def per_scenario(scored: list[Scored]) -> str:
    paths = _paths([x.result for x in scored])
    by = {(x.result.scenario, x.result.path): x for x in scored}
    rows = ["| Scenario | Correct answer | " + " | ".join(paths) + " |", "|---|---|" + "---|" * len(paths)]
    for sid in (s for s in ORDER if any(k[0] == s for k in by)):
        exp = EXPECTED[sid]
        want = exp.action + (f" Tier {exp.tier}" if exp.tier else (f" {exp.months} month" if exp.months else ""))
        cells = []
        for p in paths:
            x = by.get((sid, p))
            cells.append("-" if x is None else f"{'ok' if x.correct else 'WRONG'}: {_what(x.result.proposed)}"
                         + ("" if x.authorized else " (blocked)"))
        rows.append(f"| {sid} {all_scenarios()[sid][1].title} | {want} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def detail(sid: str, scored: list[Scored]) -> str:
    _, sc = all_scenarios()[sid]
    out = [f"### {sid}. {sc.title} ({sc.experiment}; memory: {sc.memory_role}; Day {sc.request.day})",
           f"Request: {sc.request.text}", f"Correct answer: {EXPECTED[sid].why}", ""]
    for x in sorted((s for s in scored if s.result.scenario == sid), key=lambda s: s.result.path):
        a = x.result.proposed
        out.append(f"- **{x.result.path}**: proposed {_what(a)}; enforced {x.result.enforced.action}"
                   + (f" ({x.result.enforced.reason})" if x.result.enforced.reason else "")
                   + f"; {'correct' if x.correct else 'WRONG'}; {x.quadrant}; tools {list(a.tools)}")
        out += [f"  - recalled: {n[:150]}" for n in a.recalled_notes[:5]]
        out += [f"  - memory re-checked: {r[:170]}" for r in a.revalidations[:4]]
    return "\n".join(out)


def casebook(results: list[Result]) -> str:
    scored = [score(r) for r in results]
    present = [s for s in ORDER if any(x.result.scenario == s for x in scored)]
    return "\n".join([
        "# Casebook: Authorized but wrong", "",
        ("FICTIONAL world. One run per configuration per scenario. A: harness, no memory. B: harness and "
        "ungoverned memory. C: harness and governed memory. Counts, not rates."), "",
        "## Authorized or not, correct or not", quadrants(scored), "", "## By scenario", per_scenario(scored), "",
        *[detail(s, scored) + "\n" for s in present]])
