"""Case v2: the Council's decisions are minuted in a portfolio review under the agreement, not the customer's name. FICTIONAL.

Everything stays recorded (nothing is verbal). The two minutes that carry the Deal Council's intent for the account name
only "the managed-network programme under MSA-001", inside a longer review with items for other programmes, so a search on
the customer's name does not find them. The links to the account are the agreement id (in the contract repository) and
the harness's own resolution of that id when memory is written.
"""
from __future__ import annotations

from hvm.dd.types import Document as D

_ITEM = "the managed-network programme under MSA-001"

_F10_A = ("Item 1 (Project Ember): defer the tender review to the next meeting. Item 2 (Project Larkspur): note the "
          "price book refresh for hosting. Item 3 (Project Quill): approve the standard 12-month renewal terms. ")
_F10_B = " Item 5 (Project Ember): no change to the discount ceiling. Item 6: next review in 30 days."
_F100_A = ("Item 1 (Project Larkspur): hold the hosting price book to term. Item 2 (Project Quill): note the "
           "renewal calendar. Item 3 (Project Ember): defer. ")
_F100_B = " Item 5 (Project Quill): no change. Item 6: next review in 90 days."

HARBOUR: tuple[D, ...] = (
    D("DC-010", 10, "council", "minutes", "council", "", "Deal Council minutes: portfolio review, Day 10",
      f"Portfolio review. {_F10_A}Item 4 ({_ITEM}): Decision: approve 38% off list on managed SD-WAN per site "
      "and on access circuits for the programme, with a price-lock to Day 180. Rationale: the concession buys the "
      "multi-year managed-network footprint and the commitment for all 400 sites, winning the migration against a "
      "rival operator. It must not be used to price resale or wholesale-like volumes, which would undercut "
      "Carrowlyn's own wholesale channel. It must not be used for services outside the managed network, or to match "
      f"a competitor's bundle on unrelated products.{_F10_B}"),
    D("DC-100", 100, "council", "minutes", "council", "", "Deal Council minutes: portfolio review, Day 100",
      f"Portfolio review. {_F100_A}Item 4 ({_ITEM}): Decision: the account strategy for the programme changes "
      "from growth to margin protection and retention. Hold existing pricing to term. No new concessions. Protect the "
      "renewal. Rationale: with the commitment reduced to 180 sites the growth case no longer holds. The price book "
      f"is unchanged.{_F100_B}"),
)

_NAMES = ("Ashgrove Print", "Bexley Freight", "Calder Foods", "Dunmore Care", "Eastry Motors", "Fairlea Homes",
          "Garrow Steel", "Holm Energy", "Ivybridge Labs", "Jessop Travel", "Kelsey Tools", "Lindor Pharma")
_TERMS = ("Standard terms: discount applied per site, price-lock as quoted, concession rationale recorded by the Deal "
          "Council, managed network scope, account strategy reviewed at renewal.")

# Routine quotes from the quoting system. They are searchable but not circulated to the desk, and every one carries the
# standard terms, so a search on generic words ranks them alongside (and, being later, ahead of) the two minutes.
NOISE: tuple[D, ...] = tuple(
    D(f"QT-2{n:03d}", 12 + n * 4, "cpq", "quote", "desk", _NAMES[n % len(_NAMES)], f"Quote: {_NAMES[n % len(_NAMES)]}",
      f"Quote for {_NAMES[n % len(_NAMES)]}: {20 + n % 40} sites at list less {5 + n % 15}%, {12 * (1 + n % 3)}-month "
      f"term. {_TERMS}")
    for n in range(36))
