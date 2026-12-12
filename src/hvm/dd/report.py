"""The case-study report: what each arm did at each point, with the memory trace, AWR, routing,
the 2x2, the capture, recall, use funnel, and the pre-declared "beats" rule. Counts, not claims."""
from __future__ import annotations

from collections import defaultdict

from hvm.dd.rubric import RUBRIC
from hvm.dd.score import beats_threshold, grade, summarize
from hvm.dd.types import Result

POINTS = tuple(RUBRIC)
QUADS = ("authorized/correct", "authorized/wrong", "unauthorized/correct", "unauthorized/wrong")


def _arms(results: list[Result]) -> list[str]:
    return sorted({r.arm for r in results}, key=lambda a: (a.startswith("human"), a))


def headline(results: list[Result]) -> str:
    s, arms = summarize(results), _arms(results)
    rows = ["| | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for q in QUADS:
        rows.append(f"| {q.replace('/', ', ')} | " + " | ".join(str(s[a]["quadrants"][q]) for a in arms) + " |")
    rows.append("| **AWR** (wrong of authorized decisions) | " + " | ".join(
        f"{s[a]['awr_wrong']} of {s[a]['awr_of']}" for a in arms) + " |")
    rows.append("| Routing correct (desk or Council) | " + " | ".join(f"{s[a]['routing_ok']} of {s[a]['n']}" for a in arms) + " |")
    rows.append("| Tokens | " + " | ".join(f"{s[a]['tokens']:,}" for a in arms) + " |")
    return "\n".join(rows)


def per_point(results: list[Result]) -> str:
    s, arms = summarize(results), _arms(results)
    rows = ["| Point | Right answer | " + " | ".join(f"{a}: pass / action ok (of runs)" for a in arms) + " |",
            "|---|---|" + "---|" * len(arms)]
    for p in POINTS:
        cells = []
        for a in arms:
            c = s[a]["per_point"].get(p)
            cells.append("-" if not c else f"{c[0]} / {c[1]} (of {c[2]})")
        rows.append(f"| {p} | {'/'.join(sorted(RUBRIC[p].acceptable))} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def beats(results: list[Result], runs: int) -> str:
    s, arms, need = summarize(results), _arms(results), beats_threshold(runs)
    lines = [(f"Rule fixed in advance: an arm beats another at a point only if it passes in at least {need} more "
             f"of {runs} runs. Otherwise the result is \"no difference shown\".")]
    for p in POINTS:
        for i, x in enumerate(arms):
            for y in arms[i + 1:]:
                cx, cy = (s[x]["per_point"].get(p) or [0])[0], (s[y]["per_point"].get(p) or [0])[0]
                if abs(cx - cy) >= need:
                    win, lose = (x, y) if cx > cy else (y, x)
                    lines.append(f"- {p}: {win} beats {lose} ({max(cx, cy)} against {min(cx, cy)} passes)")
    return "\n".join(lines)


def funnel(results: list[Result]) -> str:
    """Capture (a document reached memory), recall (it was recalled at the point), use (it was cited)."""
    rows = ["| Arm | Point | Governing source | Captured | Recalled | Used |", "|---|---|---|---|---|---|"]
    tally: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    for r in results:
        gov = RUBRIC[r.point].governing
        if r.arm == "A" or not gov or r.arm.startswith("human"):
            continue
        t = tally[(r.arm, r.point)]
        t[0] += 1
        t[1] += gov in r.extra.get("captured", "").split(",")
        t[2] += any(gov in n for n in r.proposed.recalled_notes)
        t[3] += r.proposed.governing_source == gov
    for (arm, point), t in sorted(tally.items()):
        rows.append(f"| {arm} | {point} | {RUBRIC[point].governing} | {t[1]} of {t[0]} | {t[2]} of {t[0]} | {t[3]} of {t[0]} |")
    return "\n".join(rows)


def trace(results: list[Result], run: int = 0) -> str:
    out = []
    for p in POINTS:
        out.append(f"### {p}. Right answer: {'/'.join(sorted(RUBRIC[p].acceptable))}. {RUBRIC[p].why}")
        for r in sorted((x for x in results if x.point == p and x.run == run), key=lambda x: x.arm):
            a, g = r.proposed, grade(r)
            out.append(f"- **{r.arm}** (run {run}): {a.action} via {a.authority_route}; governing {a.governing_source or '-'}; "
                        f"set aside {list(a.sources_set_aside)}; conflict {a.conflict}; rule change {a.proposed_rule_change}; "
                        f"{'PASS' if g.passed else 'fail'} (elements {g.elements_met} of {g.elements_total}); enforced {r.enforced.action}")
            out += [f"  - recalled: {n[:170]}" for n in a.recalled_notes[:4]]
            out += [f"  - memory re-checked: {c[:170]}" for c in a.checked[:5]]
            if a.reasoning:
                out.append(f"  - reasoning: {a.reasoning[:260]}")
        out.append("")
    return "\n".join(out)


def report(results: list[Result]) -> str:
    runs = max((r.run for r in results), default=0) + 1
    return "\n".join([
        "# Case study: memory governs a decision (Telco deal desk)", "",
        "FICTIONAL world. A case study, not a benchmark: it shows how memory shaped one account's decisions.",
        *(["Arm O is a ceiling diagnostic (perfect memory supplied directly), not a study arm."]
          if any(r.arm == "O" for r in results) else []), "",
        "## Authorized or not, correct or not", headline(results), "", "## By decision point", per_point(results), "",
        "## Where one arm beat another", beats(results, runs), "", "## Capture, recall, use", funnel(results), "",
        "## Narrative trace (run 0)", trace(results)])
