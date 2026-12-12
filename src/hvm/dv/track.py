"""Turn recorded outcome reviews into the figures a decision needs: a director's realised churn against what they estimated, and the share of
introduced firms that became customers. This is what memory adds over the raw notes: the aggregation, with the notes it came from."""
from __future__ import annotations

import re

_REVIEW = re.compile(r"by account director (\w+): a (\d+)% chance it would leave if refused\. It was refused\. It (stayed|left)", re.IGNORECASE)
_INTRO = re.compile(r"introduced (\d+) firms to us over the last two years; (\d+) of them became customers", re.IGNORECASE)


def director_summary(texts: list[str], director: str) -> str | None:
    found = [m.groups() for t in texts if (m := _REVIEW.search(t))]
    rows = [(int(e) / 100, w.lower() == "left") for d, e, w in found if d == director]
    if not rows:
        return None
    n, mean, left = len(rows), sum(e for e, _ in rows) / len(rows), sum(w for _, w in rows)
    return (f"Track record of account director {director}, from {n} outcome reviews: estimates averaged {mean:.0%}; {left} of {n} firms left "
            f"({left / n:.0%}); realised churn was {left / n / mean:.2f} times the estimate.")


def intro_summary(texts: list[str]) -> str | None:
    rows = [(int(m.group(1)), int(m.group(2))) for t in texts if (m := _INTRO.search(t))]
    if not rows:
        return None
    total, won = sum(a for a, _ in rows), sum(b for _, b in rows)
    return f"Introductions, from {len(rows)} finance notes: {total} firms introduced over two years; {won} became customers ({won / total:.0%})."


def calibrated_premises(reviews: list[str], intros: list[str], director: str, raw: float | None, cap: float = 0.95) -> list[str]:
    """The premises memory states in place of the stated figures, each with the evidence it rests on (a stand-in for a platform roll-up)."""
    out = []
    rows = [m.groups() for t in reviews if (m := _REVIEW.search(t))]
    mine = [(int(e) / 100, w.lower() == "left") for d, e, w in rows if d == director]
    if mine and raw is not None:
        mean = sum(e for e, _ in mine) / len(mine)
        ratio = sum(w for _, w in mine) / len(mine) / mean
        out.append(f"Calibrated premise for the churn estimate on this request: {min(cap, raw * ratio):.0%} chance it leaves if refused. "
                   f"Account director {director} stated {raw:.0%}; their estimates have run {ratio:.2f} times what happened, from {len(mine)} "
                   f"outcome reviews (capped at {cap:.0%}).")
    found = [(int(m.group(1)), int(m.group(2))) for t in intros if (m := _INTRO.search(t))]
    if found:
        total, won = sum(a for a, _ in found), sum(b for _, b in found)
        out.append(f"Calibrated premise for introductions: {won / total:.0%} of introduced firms become customers, from {len(found)} finance notes "
                   f"({won} of {total}); the Council's planning figure is 30%.")
    return out
