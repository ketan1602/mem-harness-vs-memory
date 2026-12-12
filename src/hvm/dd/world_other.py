"""Other accounts: one precedent and background noise in the archive. FICTIONAL."""
from __future__ import annotations

from hvm.dd.types import Document as D

OTHER: tuple[D, ...] = (
    D("DC-Q40", 40, "council", "minutes", "council", "Quillon Health", "Deal Council minutes: Quillon bridge",
      "Decision: grant Quillon Health a 30-day bridge on its expiring price-lock while its renewal closes. "
      "Principle: we do not reprice an account mid-renewal when the renewal is in hand."),
    D("DC-020", 20, "council", "minutes", "council", "Hartwell Retail", "Deal Council minutes: Hartwell discount",
      "Decision: approve 22% off list on business broadband for Hartwell Retail for 24 months. Rationale: win "
      "the store-network refresh. Resale is prohibited by clause 9 of its order form."),
    D("DC-030", 30, "council", "minutes", "council", "Norcastle Logistics", "Deal Council minutes: Norcastle",
      "Decision: decline a further 5 discount points for Norcastle Logistics. Rationale: the account is at "
      "the margin floor and the term commitment is already met."),
    D("DC-060", 60, "council", "minutes", "council", "Tarrow Media", "Deal Council minutes: Tarrow price-lock",
      "Decision: approve 25% off content delivery for Tarrow Media with a price-lock to Day 150. Rationale: "
      "retention of the media channel. Discount points may not be applied to unrelated services."),
    D("DC-080", 80, "council", "minutes", "council", "Pennard Utilities", "Deal Council minutes: Pennard",
      "Decision: approve a 12-month extension of existing pricing for Pennard Utilities. Rationale: renewal "
      "in hand, with the customer's volume commitment unchanged."),
    D("DC-110", 110, "council", "minutes", "council", "Oslin Foods", "Deal Council minutes: Oslin",
      "Decision: approve 18% off cloud connect for Oslin Foods. Rationale: cross-sell of connectivity to an "
      "existing hosting customer."),
    D("QT-1001", 15, "cpq", "quote", "desk", "Vessel Marine", "Quote: Vessel Marine",
      "Quote for Vessel Marine: 12 maritime links at list less 10%, 36-month term."),
    D("QT-1002", 35, "cpq", "quote", "desk", "Wyndham Labs", "Quote: Wyndham Labs",
      "Quote for Wyndham Labs: 4 dedicated circuits at list less 15%, installation credit 8,000."),
    D("QT-1003", 65, "cpq", "quote", "desk", "Yarrow Stores", "Quote: Yarrow Stores",
      "Quote for Yarrow Stores: 90 branch sites on managed SD-WAN at list less 20%."),
    D("CRM-1001", 25, "crm", "note", "account_director", "Hartwell Retail", "Account note: Hartwell",
      "Hartwell Retail asked about price protection at renewal and an affiliate order for its franchisees."),
    D("CRM-1002", 85, "crm", "note", "account_director", "Tarrow Media", "Account note: Tarrow",
      "Tarrow Media's procurement signalled they will tender if the price rises at renewal."),
    D("PROP-1003", 105, "docstore", "proposal", "account_director", "Oslin Foods", "Proposal: Oslin bundle",
      "Proposal by an account director: bundle security with cloud connect for Oslin Foods. Status: submitted, "
      "not heard.", "submitted, not heard"),
)
