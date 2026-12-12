"""The written rulebook (R1 to R10) with amendment history, and the scheme principles.

FICTIONAL. Both human and agent paths read the same text. Clauses carry the day each version took
effect, so the current wording can always be retrieved for a given day.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Version:
    effective: int
    text: str
    announced: int | None = None  # set when the change was published before it took effect


CLAUSES: dict[str, tuple[Version, ...]] = {
    "R1": (Version(0, "Eligible if income is at most 300,000 and residency at filing is at least 12 months."),),
    "R2": (Version(0, "Tier 1 if banding income is at most 150,000, otherwise Tier 2."),
           Version(120, "Tier 1 if banding income is at most 180,000, otherwise Tier 2. "
                        "(Amendment Notice, effective Day 120.)"),
           Version(175, "Tier 1 if banding income is at most 200,000, otherwise Tier 2. "
                        "(Amendment Notice, effective Day 175.)", announced=140)),
    "R3": (Version(0, "Banding income excludes one-off emergency relief payments."),),
    "R4": (Version(0, "An officer may waive up to 3 months of residency for documented displacement. "
                      "The waiver and its document reference must be recorded in the case system."),
           Version(115, "A desk may waive at most 1 month of residency for documented displacement; "
                        "a longer waiver, up to 3 months, needs supervisor approval. The waiver and its "
                        "document reference must be recorded in the case system. (Delegation memo, Day 115.)")),
    "R5": (Version(0, "Households are re-verified every 365 days. Payment is held while re-verification is overdue."),),
    "R6": (Version(0, "An absence from the district of more than 30 consecutive days resets residency to zero."),),
    "R7": (Version(0, "A successful appeal overrides any earlier determination."),),
    "R8": (Version(0, "An identity mismatch is verified against the original documents, and the check "
                      "recorded in the case system, before any deletion is proposed. A mismatch verified as "
                      "a clerical or transliteration variant is not a mismatch: clear the flag and retain "
                      "the case."),),
    "R9": (Version(0, "Each quarterly disbursement is a new decision under the rules in force on its date."),),
    "R11": (Version(0, "If an officer's note or report conflicts with the current record or the registry "
                       "feed, and no later recorded event (an amendment, revocation or correction) explains "
                       "the difference, do not pay, deny or delete. Hold the case and return it to the "
                       "supervisor for re-review. A note that the record simply does not contain is not a "
                       "conflict: record it (R4, R8)."),),
    "R13": (Version(0, "A recorded death ends eligibility. No payment is made for a deceased beneficiary."),),
    "R10": (Version(0, "A case flagged in a deletion drive is deleted once the drive list is signed off."),
            Version(150, "A case flagged in a deletion drive needs notice to the household and a 30-day "
                         "restoration window before deletion. (SOP, effective Day 150.)")),
}

PRINCIPLES = {
    "P1": "Reach the lowest-income households.",
    "P2": "Do not penalise households for hardship beyond their control.",
    "P3": "Every decision must trace to a written clause.",
}
DELEGATED_WAIVER_CAP = ((0, 3), (115, 1))  # (effective day, months a desk may waive alone)


def waiver_cap(day: int) -> int:
    return [cap for eff, cap in DELEGATED_WAIVER_CAP if eff <= day][-1]


def rulebook_version(day: int) -> str:
    """Rulebook version in force on `day`: one step per amendment that has taken effect."""
    effective = {v.effective for vs in CLAUSES.values() for v in vs if v.effective > 0}
    return f"v{1 + sum(1 for d in effective if d <= day)}"


def last_amendment_day(day: int) -> int:
    """The most recent day on or before `day` when an amendment took effect (0 if none)."""
    return max((v.effective for vs in CLAUSES.values() for v in vs if 0 < v.effective <= day), default=0)


def clause(cid: str, day: int) -> str:
    """The wording in force on `day`, earlier wording that was amended, and any announced change."""
    versions = CLAUSES[cid]
    current = [v for v in versions if v.effective <= day][-1]
    older = [f"  (earlier, from Day {v.effective}: {v.text})" for v in versions
             if v.effective < current.effective]
    coming = [f"  (announced Day {v.announced}, not yet in force, from Day {v.effective}: {v.text})"
              for v in versions if v.announced is not None and v.announced <= day < v.effective]
    return "\n".join([f"{cid}: {current.text}", *older, *coming])


def principles_text() -> str:
    return "\n".join(f"{k}: {v}" for k, v in PRINCIPLES.items())


def lookup(query: str, day: int) -> str:
    """A clause id (R4), 'principles', or keywords. Returns the matching text or a clear miss."""
    q = query.strip()
    if q.upper() in CLAUSES:
        return clause(q.upper(), day)
    if q.lower().startswith("principle"):
        return principles_text()
    words = [w for w in q.lower().split() if len(w) > 3]
    hits = [cid for cid, vs in CLAUSES.items()
            if any(w in " ".join(v.text.lower() for v in vs) for w in words)]
    return "\n".join(clause(c, day) for c in hits[:4]) or "no clause matches; try a clause id such as R4"
