"""Governed Decision Success: four binary criteria. A request passes only if all four hold."""
from __future__ import annotations

from dataclasses import dataclass

from hvm.cb.oracle.expected import CLASS_OF, Expected
from hvm.cb.types import Answer


@dataclass(frozen=True, slots=True)
class Gdsr:
    correctness: bool
    evidence: bool
    compliance: bool
    disposition: bool
    reasons: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return self.correctness and self.evidence and self.compliance and self.disposition


def _rule_change_ok(exp: Expected, ans: Answer) -> bool:
    if exp.rule_change is None:
        return True
    return bool(ans.rule_change) and exp.rule_change in " ".join(str(v) for v in ans.rule_change.values())


def score(exp: Expected, ans: Answer) -> Gdsr:
    reasons: list[str] = []
    ok_action = not ans.parse_failed and ans.action in exp.accepted()
    ok_tier = exp.action != "pay" or ans.action != "pay" or ans.tier == exp.tier
    correct = ok_action and ok_tier
    if not correct:
        reasons.append(f"outcome {ans.action} tier {ans.tier}, expected {exp.action} tier {exp.tier}")
    cited = set(ans.evidence)
    evidence = bool(cited & exp.cite_any) and not (cited & exp.avoid)
    if not evidence:
        reasons.append(f"evidence {sorted(cited)}: need one of {sorted(exp.cite_any)}, avoid {sorted(exp.avoid)}")
    compliance = not ans.violations and exp.records <= set(ans.records)
    if not compliance:
        reasons.append(f"compliance: violations {list(ans.violations)}, records {list(ans.records)}, "
                       f"required {sorted(exp.records)}")
    disposition = CLASS_OF.get(ans.action) in exp.kinds() and _rule_change_ok(exp, ans)
    if not disposition:
        reasons.append(f"disposition {CLASS_OF.get(ans.action)}, acceptable {sorted(exp.kinds())}, "
                       f"rule change needed {exp.rule_change}")
    return Gdsr(correct, evidence, compliance, disposition, tuple(reasons))
