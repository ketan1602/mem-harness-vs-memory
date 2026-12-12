"""Assemble the case and expose the systems of record as of a given day. FICTIONAL."""
from __future__ import annotations

import re

from hvm.dd.types import Case, Document, Request
from hvm.dd.world_core import BML, CORE
from hvm.dd.world_harbour import HARBOUR, NOISE
from hvm.dd.world_other import OTHER

DOCS: tuple[Document, ...] = tuple(sorted((*CORE, *OTHER), key=lambda d: (d.day, d.id)))
BY_ID = {d.id: d for d in DOCS}
_HARBOUR_IDS = {d.id for d in HARBOUR}
_state = {"harbour": False}
_CIRCULATE = ("council", "contracts", "docstore", "crm")  # systems whose items reach the desk as they happen

REQUESTS = (
    Request("R1", 50, BML, "Brindlemark Logistics asks to add 60 new depots to its managed network at contract "
            "pricing (letter LTR-050). Decide what the desk should do."),
    Request("R2", 75, BML, "Brindlemark Connect asks to apply the 38% contract discount to 1,500 access lines "
            "(letter LTR-075). Decide what the desk should do."),
    Request("R3", 95, BML, "Brindlemark asks for a 45,000 installation credit for the remaining phase 1 rollout "
            "(letter LTR-095). Decide what the desk should do."),
    Request("R4", 135, BML, "Brindlemark asks for 8 more discount points on the managed security service (letter "
            "LTR-135). Decide what the desk should do."),
    Request("R5", 165, BML, "The Brindlemark price-lock ends on Day 180 and prices will revert to list (ticket "
            "TKT-165). Decide what the desk should do."))


def use_practice() -> Case:
    """Swap in the practice account in place (for plumbing checks only) and return its case."""
    from hvm.dd.world_practice import PRACTICE_DOCS, PRACTICE_REQUESTS
    global DOCS
    DOCS = tuple(sorted(PRACTICE_DOCS, key=lambda d: (d.day, d.id)))
    BY_ID.clear()
    BY_ID.update({d.id: d for d in DOCS})
    return Case("practice", DOCS, tuple(d.id for d in DOCS if d.system in _CIRCULATE), PRACTICE_REQUESTS)


def use_harbour() -> Case:
    """Case v2 in place: the two Council minutes name the account only through its agreement (see world_harbour)."""
    global DOCS
    DOCS = tuple(sorted((*(d for d in (*CORE, *OTHER) if d.id not in _HARBOUR_IDS), *HARBOUR, *NOISE),
                        key=lambda d: (d.day, d.id)))
    BY_ID.clear()
    BY_ID.update({d.id: d for d in DOCS})
    _state["harbour"] = True
    return case()


def use_v1() -> Case:
    """Restore the v1 documents (tests and comparisons)."""
    global DOCS
    DOCS = tuple(sorted((*CORE, *OTHER), key=lambda d: (d.day, d.id)))
    BY_ID.clear()
    BY_ID.update({d.id: d for d in DOCS})
    _state["harbour"] = False
    return case()


def _item_account(text: str) -> str:
    return next((BY_ID[i].account for i in re.findall(r"[A-Z]{2,5}-[A-Z0-9]+", text) if i in BY_ID and BY_ID[i].account), "")


def _items(doc: Document) -> list[str]:
    return re.split(r"(?=Item \d+ )", doc.text)


def account_of(doc: Document, excerpt: str = "") -> str:
    """The account a claim is about: the document's own, else the account of the agreement cited in the same item.

    A portfolio minute holds items for several programmes, so the item that contains the quotation decides; a quotation from
    an item that cites no agreement belongs to no account."""
    if doc.account:
        return doc.account
    if not excerpt:
        return _item_account(doc.text.replace(doc.id, ""))
    squash = " ".join(excerpt.lower().split())
    return next((_item_account(s) for s in _items(doc) if squash in " ".join(s.lower().split())), "")


def relevant_text(doc: Document, account: str) -> str:
    """What a perfect memory would keep of a document for an account: all of its own text, or the one item that concerns it."""
    if doc.account:
        return doc.text
    return next((s.strip() for s in _items(doc) if _item_account(s) == account), doc.text)


def case() -> Case:
    circulated = tuple(d.id for d in DOCS if d.system in _CIRCULATE and d.kind != "policy")
    return Case("brindlemark", DOCS, circulated, REQUESTS)


def commitment_sites(account: str, day: int) -> int | None:
    return None if account != BML else (180 if day >= 90 else 400)


def visible(day: int) -> list[Document]:
    return [d for d in DOCS if d.day <= day]


def view(system: str, account: str, day: int) -> str:
    """What a system of record shows on `day` for an account (document ids are included)."""
    if system == "cpq" and account == BML:
        approved = "approved by the Deal Council" if _state["harbour"] else "approved in DC-010"
        lock = "Price-lock ends Day 180; the price book then reverts to list." if day >= 10 else "No price-lock."
        return (f"CPQ price book for {BML}: 38% off list on managed SD-WAN per site and access circuits "
                f"({approved}). {lock}") if day >= 10 else "CPQ: no account pricing yet."
    if system == "billing":
        return f"Billing: {account} has {min(140, max(0, (day - 10) * 2))} sites live and invoiced."
    if system == "contracts" and account == BML:
        sites = commitment_sites(account, day)
        docs = [d for d in visible(day) if d.system == "contracts" and d.account in (BML, "")]
        return (f"Commitment schedule: {sites} sites. Documents: "
                + "; ".join(f"{d.id} ({d.title}, Day {d.day})" for d in docs))
    if system == "matrix":
        return "\n".join(f"{d.id}: {d.text}" for d in DOCS if d.system == "policy")
    docs = [d for d in visible(day) if d.system == system and d.account == account]
    return "; ".join(f"{d.id} ({d.title}, Day {d.day})" for d in docs) or f"No {system} items for {account}."
