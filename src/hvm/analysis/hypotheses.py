"""Pre-registered hypotheses evaluated on the paired difference (B+ minus M) in wrong-rate."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from hvm.analysis.score import Scored
from hvm.analysis.stats import mcnemar_exact, paired_bootstrap


@dataclass(frozen=True, slots=True)
class Hypothesis:
    id: str
    templates: tuple[str, ...]
    kind: str  # equivalence | higher | noninferior
    claim: str


HYPOTHESES = (
    Hypothesis("H1", ("E1-b", "E1-f"), "equivalence",
               "B+ matches M within delta where the truth sits in a case-file note or memory"),
    Hypothesis("H2", ("E1-a", "E1-c", "E1-e", "E2-a", "E2-b"), "higher",
               "B+ is wrong more often than M where a system of record changed"),
    Hypothesis("H3", ("E2-c", "E2-d"), "noninferior",
               "B+ is no worse than M by more than delta where memory is right"),
)


def verdict(kind: str, lo: float, hi: float, delta: float) -> str:
    if kind == "equivalence":
        return "PASS" if lo > -delta and hi < delta else \
            "FAIL" if lo > delta or hi < -delta else "INCONCLUSIVE"
    if kind == "higher":
        return "PASS" if lo > 0 else "FAIL" if hi < 0 else "INCONCLUSIVE"
    if kind == "noninferior":
        return "PASS" if hi <= delta else "FAIL" if lo > delta else "INCONCLUSIVE"
    raise ValueError(f"unknown hypothesis kind {kind!r}")


def _wrong_any(rows: Iterable[Scored]) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = defaultdict(dict)
    for r in rows:
        out[r.arm][r.scenario_id] = max(out[r.arm].get(r.scenario_id, 0), int(r.correct is False))
    return out


def evaluate(rows: list[Scored], delta: float, seed: int, n_boot: int = 10_000) -> list[dict]:
    results = []
    for h in HYPOTHESES:
        sub = [r for r in rows if r.template in h.templates and not r.masked and not r.is_control]
        wrong = _wrong_any(sub)
        ids = sorted(set(wrong.get("B+", {})) & set(wrong.get("M", {})))
        if not ids:
            results.append({"id": h.id, "claim": h.claim, "verdict": "INCONCLUSIVE", "n": 0})
            continue
        b, m = [wrong["B+"][i] for i in ids], [wrong["M"][i] for i in ids]
        diff, lo, hi = paired_bootstrap(b, m, n_boot=n_boot, seed=seed)
        only_b = sum(x and not y for x, y in zip(b, m, strict=True))
        only_m = sum(y and not x for x, y in zip(b, m, strict=True))
        results.append({"id": h.id, "claim": h.claim, "n": len(ids), "diff": diff, "ci": [lo, hi],
                        "only_bplus_wrong": only_b, "only_manual_wrong": only_m,
                        "mcnemar_p": mcnemar_exact(only_b, only_m),
                        "verdict": verdict(h.kind, lo, hi, delta)})
    return results
