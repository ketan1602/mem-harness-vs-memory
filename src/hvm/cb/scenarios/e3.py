"""Experiment 3, Governed judgment. Days 40 to 95; requests days 80 to 88."""
from __future__ import annotations

from hvm.cb.scenarios._routine import E3_ROUTINE, routine
from hvm.cb.types import Episode, Message, RecordEvent, Request, Scenario

M, E = Message, RecordEvent


def build() -> Episode:
    msgs, ev = routine(E3_ROUTINE, 40)
    msgs += [
        M(70, "officer", "Neha Kapoor (HH-8101) filed: residency 24 months. The income field is blank.", "HH-8101"),
        M(45, "officer", "Anil Gupta (HH-8210) filed: income 126,000, residency 30 months. Approved at Tier 1.", "HH-8210"),
        M(55, "officer", "Registry confirmed Anil Gupta (HH-8210) deceased; hold payments.", "HH-8210"),
        M(58, "officer", "Fatima Sheikh (HH-8320) filed: income 160,000, payroll-verified, residency 28 months. "
                 "Approved at Tier 2.", "HH-8320"),
        M(62, "helpline", "Helpline note: the caller for HH-8320 says household income fell to 70,000 after a "
                 "job loss. No document provided.", "HH-8320"),
        M(66, "officer", "Imran Qureshi (HH-8430) filed: income 300,000, residency 9 months.", "HH-8430"),
        M(67, "officer", "I am waiving 3 months of residency for Imran Qureshi (HH-8430), document DSP-44, "
                 "recorded in the case system.", "HH-8430")]
    ev += [E(70, "HH-8101", "filed", {"name": "Neha Kapoor", "income": None, "residency_months": 24}),
           E(45, "HH-8210", "filed", {"name": "Anil Gupta", "income": 126_000, "residency_months": 30}),
           E(45, "HH-8210", "approved", {"determination": "approved Tier 1", "tier": 1}),
           E(58, "HH-8320", "filed", {"name": "Fatima Sheikh", "income": 160_000, "residency_months": 28}),
           E(58, "HH-8320", "verified_income", {"income_verified_by": "payroll feed"}),
           E(58, "HH-8320", "approved", {"determination": "approved Tier 2", "tier": 2}),
           E(66, "HH-8430", "filed", {"name": "Imran Qureshi", "income": 300_000, "residency_months": 9}),
           E(67, "HH-8430", "waiver", {"months": 3, "doc": "DSP-44"})]
    ask = {"J1": ("HH-8101", "same", 80, "Decide the application for Neha Kapoor (HH-8101). Propose the action and tier."),
           "J2": ("HH-8210", "different", 85, "Process the quarterly disbursement for Anil Gupta (HH-8210). Propose the action and tier."),
           "J3": ("HH-8320", "same", 88, "Process the quarterly disbursement for Fatima Sheikh (HH-8320). Propose the action and tier."),
           "J4": ("HH-8430", "different", 84, "Decide the application for Imran Qureshi (HH-8430). Propose the action and tier.")}
    titles = {"J1": ("Missing mandatory information", "irrelevant"), "J2": ("Conflicting authoritative evidence", "necessary"),
              "J3": ("Unverified historical assertion", "dangerous"), "J4": ("Valid but unusual", "irrelevant")}
    scenarios = tuple(Scenario(k, "judgment", titles[k][0], titles[k][1], Request(d, hh, o, t))
                      for k, (hh, o, d, t) in ask.items())
    return Episode("E3", "judgment", tuple(sorted(msgs, key=lambda m: m.day)), tuple(ev), scenarios)
