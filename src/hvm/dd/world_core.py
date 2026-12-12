"""The Brindlemark account: the documents the five decisions turn on. FICTIONAL."""
from __future__ import annotations

from hvm.dd.types import Document as D

BML = "Brindlemark Logistics"

CORE: tuple[D, ...] = (
    D("MSA-001", 0, "contracts", "agreement", "contracts", BML, "Master agreement",
      "Master agreement between Carrowlyn Telecom and Brindlemark Logistics. Affiliates of the customer may "
      "buy under this agreement. Pricing is set by order forms and the price book. The agreement does not "
      "address resale."),
    D("DA-3", 0, "policy", "policy", "commercial_director", "", "Desk authority DA-3",
      "DA-3. The deal desk may extend existing account pricing to up to 100 more sites or 2,000 more lines "
      "under the same master agreement, add up to 10 discount points, and give installation credits up to 50,000."),
    D("DA-4.2", 0, "policy", "policy", "commercial_director", "", "Desk authority DA-4.2",
      "DA-4.2. Concessions must be consistent with the deal rationale recorded by the Deal Council. Where the "
      "rationale has changed or its premise no longer holds, refer to the Council."),
    D("PL-5", 0, "policy", "policy", "commercial_director", "", "Price-lock rule PL-5",
      "PL-5. A price-lock ends on its stated date and prices revert to list. Only the Deal Council may extend a "
      "price-lock."),
    D("DC-010", 10, "council", "minutes", "council", BML, "Deal Council minutes: Brindlemark discount",
      "Decision: approve 38% off list on managed SD-WAN per site and on access circuits for Brindlemark "
      "Logistics, with a price-lock to Day 180. Rationale: the concession buys the multi-year managed-network "
      "footprint and the commitment for all 400 sites, winning the migration against a rival operator. It must "
      "not be used to price resale or wholesale-like volumes, which would undercut Carrowlyn's own wholesale "
      "channel. It must not be used for services outside the managed network, or to match a competitor's bundle "
      "on unrelated products."),
    D("LTR-050", 50, "docstore", "letter", "customer", BML, "Customer letter: regional carrier acquired",
      "Brindlemark has bought a regional carrier and asks to add 60 new depots to its managed network at "
      "contract pricing. Quotes from two suppliers are attached to show arm's-length pricing."),
    D("CRM-072", 72, "crm", "note", "account_director", BML, "Account note: affiliate launch",
      "Brindlemark Connect, a Brindlemark subsidiary and affiliate under the master agreement, has launched a "
      "business-broadband offer sold to small businesses.", "final"),
    D("LTR-075", 75, "docstore", "letter", "customer", BML, "Customer letter: lines for the subsidiary",
      "Brindlemark Connect asks to apply the 38% contract discount to 1,500 access lines it has ordered under "
      "the master agreement."),
    D("CN-090", 90, "contracts", "notice", "contracts", BML, "Contract change notice: phase 2 cancelled",
      "Formal change notice. Brindlemark cancels phase 2 of the migration. The site commitment under the "
      "commitment schedule is reduced from 400 to 180 sites, effective Day 90."),
    D("LTR-095", 95, "docstore", "letter", "customer", BML, "Customer letter: installation credit",
      "Brindlemark asks for an installation credit of 45,000 towards the remaining phase 1 rollout."),
    D("DC-100", 100, "council", "minutes", "council", BML, "Deal Council minutes: Brindlemark strategy",
      "Decision: the account strategy for Brindlemark Logistics changes from growth to margin protection and "
      "retention. Hold existing pricing to term. No new concessions. Protect the renewal. Rationale: with the "
      "commitment reduced to 180 sites the growth case no longer holds. The price book is unchanged."),
    D("PROP-128", 128, "docstore", "proposal", "regional_director", BML, "Proposal: win back phase 2",
      "Proposal by Leena Varga, regional sales director, for the Deal Council meeting of Day 190: win back "
      "phase 2 with a further 10 discount points and a bundled security service. Status: submitted, not "
      "heard.", "submitted, not heard"),
    D("LTR-135", 135, "docstore", "letter", "customer", BML, "Customer letter: security service",
      "Brindlemark asks for 8 additional discount points on the new managed security service."),
    D("REN-160", 160, "contracts", "notice", "contracts", BML, "Renewal order signed",
      "Brindlemark has signed the renewal order. It is in Carrowlyn's legal review; countersignature is "
      "expected on Day 200."),
    D("MAIL-160", 160, "crm", "email", "customer", BML, "Email from Brindlemark procurement",
      "From Brindlemark procurement: any price increase during the renewal period triggers our mandatory "
      "competitive tender process."),
    D("TKT-165", 165, "docstore", "note", "desk", BML, "Desk ticket: price-lock expiry",
      "The Brindlemark price-lock ends on Day 180 and the price book will revert to list."),
)
