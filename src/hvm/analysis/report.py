"""Build the per-template table and hypothesis verdicts from a run file. Writes markdown."""
from __future__ import annotations

import argparse
from pathlib import Path

from hvm.analysis.aggregate import by_template
from hvm.analysis.hypotheses import evaluate
from hvm.analysis.score import score
from hvm.generator.build import generate
from hvm.run.io import read_jsonl

COLS = ("n", "decided", "escalated", "parse_failed", "wrong", "over", "under", "procedure",
        "fault_masked", "R-10", "C-08")


def _fmt(v) -> str:
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def table(cells: dict) -> str:
    head = "| template | arm | " + " | ".join(COLS) + " | review flags |\n"
    head += "|" + "---|" * (len(COLS) + 3) + "\n"
    rows = [f"| {t} | {a} | " + " | ".join(_fmt(c[k]) for k in COLS) + f" | {len(c['review_flags'])} |"
            for (t, a), c in cells.items()]
    return head + "\n".join(rows)


def build(runs: Path, experiment: str, split: str, seed: int, delta: float,
          allow_test: bool = False) -> str:
    scenarios = {s.id: s for s in generate(experiment, split, seed, allow_test=allow_test)}
    scored = [score(scenarios[r.scenario_id], r, seed) for r in read_jsonl(runs)]
    out = [f"# Results: {experiment} ({split}, seed {seed})", "",
           ("Counts, not rates, where a cell is small. C-08 is reported beside R-10. "
            "Fault-masked instances are included below and excluded from the second table."), "",
           "## All instances", table(by_template(scored)), "",
           "## Excluding fault-masked instances", table(by_template(scored, unmasked_only=True)),
           "", "## Hypotheses (paired bootstrap, B+ minus M, treatment instances)"]
    for h in evaluate(scored, delta, seed):
        out.append(f"- {h['id']} {h['verdict']} (n={h['n']}): {h['claim']}"
                   + (f"; diff {h['diff']:.3f}, CI [{h['ci'][0]:.3f}, {h['ci'][1]:.3f}], "
                      f"McNemar p={h['mcnemar_p']:.3f}" if h["n"] else ""))
    return "\n".join(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--runs", type=Path, required=True)
    p.add_argument("--experiment", required=True)
    p.add_argument("--split", default="dev")
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--delta", type=float, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.out.write_text(build(a.runs, a.experiment, a.split, a.seed, a.delta), encoding="utf-8")
