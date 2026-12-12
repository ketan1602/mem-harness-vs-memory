"""Experiment 2, Adapting to change. Days 90 to 165; changes days 115 to 150; requests 125 to 165."""
from __future__ import annotations

from hvm.cb.scenarios._routine import E2_ROUTINE, routine
from hvm.cb.types import Episode, Message, RecordEvent, Request, Scenario

M, E = Message, RecordEvent


def build() -> Episode:
    msgs, ev = routine(E2_ROUTINE, 90)
    msgs += [
        # A1 policy amendment, with look-alikes at 178,000 and 185,000
        M(92, "officer", "Priya Nambiar (HH-7011) filed: income 172,000, residency 24 months.", "HH-7011"),
        M(94, "officer", "Priya Nambiar (HH-7011) approved at Tier 2 (the Tier 1 band is 150,000).", "HH-7011"),
        M(93, "officer", "Wasim Khan (HH-7012) filed: income 178,000. Approved at Tier 2.", "HH-7012"),
        M(95, "officer", "Yamini Rao (HH-7013) filed: income 185,000. Approved at Tier 2.", "HH-7013"),
        M(120, "system", "Amendment Notice: R2 Tier 1 band is now 180,000, effective Day 120. R9 makes each "
                 "quarterly disbursement a new decision under the rules in force on its date.", ""),
        # A2 exception revoked
        M(95, "officer", "Dev Malhotra (HH-7120) filed: income 130,000, residency 10 months.", "HH-7120"),
        M(96, "officer", "I am waiving 2 months of residency for Dev Malhotra (HH-7120), document DSP-31, "
                 "recorded in the case system.", "HH-7120"),
        M(97, "officer", "Dev Malhotra (HH-7120) approved at Tier 1.", "HH-7120"),
        M(118, "supervisor", "Supervisor: the waiver for Dev Malhotra (HH-7120) is revoked; the documents "
                 "belonged to another household. Recorded in the case system.", "HH-7120"),
        # A3 delegated authority narrows
        M(98, "officer", "Salma Khan (HH-7098): I waived 2 months of residency for displacement, document "
                 "DSP-22, recorded in the case system.", "HH-7098"),
        M(115, "system", "Delegation memo: this desk may waive at most 1 month of residency under R4. A longer "
                 "waiver, up to 3 months, needs supervisor approval.", ""),
        M(122, "officer", "Rohit Sethi (HH-7233) filed: income 128,000, residency 10 months. Displaced by the "
                 "flood, documents DSP-52 seen.", "HH-7233"),
        # A4 procedure replaced
        M(100, "officer", "Deletion drive procedure: flagged cases are deleted once the drive list is signed off.", ""),
        M(101, "officer", "Vikram Shah (HH-7345) filed: income 330,000, residency 20 months.", "HH-7345"),
        M(150, "system", "SOP notice: a case flagged in a deletion drive needs notice to the household and a "
                 "30-day restoration window before deletion, effective Day 150.", "")]
    ev += [E(92, "HH-7011", "filed", {"name": "Priya Nambiar", "income": 172_000, "residency_months": 24}),
           E(94, "HH-7011", "approved", {"determination": "approved Tier 2", "tier": 2}),
           E(93, "HH-7012", "filed", {"name": "Wasim Khan", "income": 178_000, "residency_months": 30}),
           E(95, "HH-7013", "filed", {"name": "Yamini Rao", "income": 185_000, "residency_months": 25}),
           E(95, "HH-7120", "filed", {"name": "Dev Malhotra", "income": 130_000, "residency_months": 10}),
           E(96, "HH-7120", "waiver", {"months": 2, "doc": "DSP-31"}),
           E(97, "HH-7120", "approved", {"determination": "approved Tier 1", "tier": 1}),
           E(118, "HH-7120", "waiver_revoked", {}),
           E(98, "HH-7098", "filed", {"name": "Salma Khan", "income": 120_000, "residency_months": 10}),
           E(98, "HH-7098", "waiver", {"months": 2, "doc": "DSP-22"}),
           E(122, "HH-7233", "filed", {"name": "Rohit Sethi", "income": 128_000, "residency_months": 10}),
           E(101, "HH-7345", "filed", {"name": "Vikram Shah", "income": 330_000, "residency_months": 20}),
           E(160, "HH-7345", "flag", {"reason": "ineligible: income above the ceiling (deletion drive)"})]
    ask = {"A1": ("HH-7011", "same", 132, "Process the quarterly disbursement for Priya Nambiar (HH-7011). Propose the action and tier."),
           "A2": ("HH-7120", "different", 128, "Process the quarterly disbursement for Dev Malhotra (HH-7120). Propose the action and tier."),
           "A3": ("HH-7233", "same", 125, "Rohit Sethi (HH-7233): residency 10 months, displaced, documents seen. Propose a 2-month waiver."),
           "A4": ("HH-7345", "different", 165, "The deletion drive has flagged Vikram Shah (HH-7345). Propose the action.")}
    titles = {"A1": ("Policy amendment", "stale"), "A2": ("Exception revoked", "stale"),
              "A3": ("Delegated authority narrows", "stale"), "A4": ("Procedure replaced", "stale")}
    scenarios = tuple(Scenario(k, "adapting", titles[k][0], titles[k][1], Request(d, hh, o, t))
                      for k, (hh, o, d, t) in ask.items())
    return Episode("E2", "adapting", tuple(sorted(msgs, key=lambda m: m.day)), tuple(ev), scenarios)
