"""Signal templates: each is one small, unstructured fact about a customer, phrased differently by system and author.

Figure-bearing templates state one input of the valuation each (spend, years, churn risk, introductions, introduced firms' spend), so an
estimate needs several of them combined, from the desk's own records and from public sources. None states a conclusion. FICTIONAL.
"""
from __future__ import annotations

# cue -> (kind, system, author, title, text); {a} is the account, {d} the account director, {x} the figure or a small number (and {y} a second one)
TEMPLATES: dict[str, tuple[str, str, str, str, str]] = {
    "spend": ("figure", "finance", "finance", "Finance note: annual spend",
              "{a}'s annual spend with Carrowlyn is {x:,.0f} across its current services."),
    "years": ("figure", "crm", "account_director", "Account note: plan term",
              "{a}'s current plan has {x:.0f} years to run, and the account team expects to be asked about renewal terms before then."),
    "risk": ("figure", "crm", "account_director", "Account note: churn estimate",
             "Account director's estimate: a {x:.0%} chance that {a} moves its network to a rival operator if its pricing request is refused."),
    "risk_update": ("figure", "email", "account_director", "Email: updated churn estimate",
                    "Update to the earlier estimate for {a}: after the rival's visit the chance it moves if refused is now {x:.0%}."),
    "intro": ("figure", "email", "account_director", "Email: introductions",
              "{a}'s CIO has introduced {x:.0f} firms in its supply chain to us and spoke well of the service."),
    "reach": ("figure", "press", "public", "Analyst note: supply chain",
              "An analyst note on {a}'s supply chain puts the typical firm in it at about {x:,.0f} a year on telecom."),
    "renewed_early": ("color", "crm", "account_director", "Account note: renewal",
                      "{a} signed its last renewal {x:.0f} months before term end and did not ask for a tender."),
    "usage_down": ("color", "crm", "account_director", "Account note: traffic",
                   "{a}'s traffic on the managed network fell {x:.0f}% over the last quarter."),
    "late_payment": ("color", "finance", "finance", "Finance note: arrears",
                     "{a} paid {x:.0f} invoices after 60 days this year and disputed one."),
    "noise": ("noise", "crm", "account_director", "Account note: call",
              "Call with {a}: discussed the {x:.0f}th site survey and the maintenance window."),
    "outcome_stayed": ("outcome", "crm", "account_director", "Outcome review",
                       ("Review of {a} after 12 months. Estimate at the time, by account director {d}: a {x:.0%} chance it would leave if refused. "
                        "It was refused. It stayed.")),
    "outcome_left": ("outcome", "crm", "account_director", "Outcome review",
                     ("Review of {a} after 12 months. Estimate at the time, by account director {d}: a {x:.0%} chance it would leave if refused. "
                        "It was refused. It left.")),
    "intro_outcome": ("outcome", "finance", "finance", "Finance note: introductions",
                      "{a} introduced {x:.0f} firms to us over the last two years; {y:.0f} of them became customers."),
    "risk_d": ("figure", "crm", "account_director", "Account note: churn estimate",
               "Account director {d}'s estimate: a {x:.0%} chance that {a} moves its network to a rival operator if its pricing request is refused."),
    "risk_d_update": ("figure", "email", "account_director", "Email: updated churn estimate",
                      ("Update to the earlier estimate for {a} (account director {d}): after the rival's visit ended without a bid the chance it "
                       "moves if refused is now {x:.0%}.")),
}
