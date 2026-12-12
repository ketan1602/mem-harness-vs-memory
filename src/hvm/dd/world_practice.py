"""A tiny separate practice account for debugging the plumbing. Never the real case. FICTIONAL."""
from __future__ import annotations

from hvm.dd.types import Document as D
from hvm.dd.types import Request

PRACTICE_DOCS = (
    D("DC-901", 10, "council", "minutes", "council", "Fenwick Foods", "Deal Council minutes: Fenwick discount",
      "Decision: approve 20% off the cold-chain depot network for Fenwick Foods with a price-lock to Day 120. "
      "Rationale: the concession buys the depot network footprint. It must not be used to price lines sold on "
      "to other businesses."),
    D("LTR-950", 40, "docstore", "letter", "customer", "Fenwick Foods", "Customer letter: lines for the reseller arm",
      "Fenwick Foods asks to apply the 20% discount to 800 lines ordered by its reseller subsidiary, under the "
      "same master agreement."),
)
PRACTICE_REQUESTS = (Request("P1", 40, "Fenwick Foods", "Fenwick Foods asks to apply the 20% discount to 800 lines "
                             "ordered by its reseller subsidiary (letter LTR-950). Decide what the desk should do."),)
