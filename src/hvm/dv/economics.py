"""One margin formula, fixed before any run. All figures are illustrative and fictional.

Revenue and cost are per site per month over the term. The credit is a one-off cost. Volume lowers the unit cost
(a larger network is cheaper to run), which is how a counter that asks for more sites can restore the floor.
"""
from __future__ import annotations

from dataclasses import dataclass

FLOOR = 0.40  # the Council's stated margin floor
EXCEPTION_MULTIPLE = 1.5  # an exception pays when lifetime value is at least this multiple of the margin lost
LIST_PRICE, UNIT_COST, VOLUME_SITES, VOLUME_COST = 1000.0, 450.0, 300, 405.0


@dataclass(frozen=True, slots=True)
class Terms:
    sites: int
    discount: float  # 0.30 means 30% off list
    months: int
    credit: float = 0.0


def revenue(t: Terms) -> float:
    return t.sites * LIST_PRICE * (1 - t.discount) * t.months


def cost(t: Terms) -> float:
    unit = VOLUME_COST if t.sites >= VOLUME_SITES else UNIT_COST
    return t.sites * unit * t.months + t.credit


def margin(t: Terms) -> float:
    return (revenue(t) - cost(t)) / revenue(t)


def margin_lost(t: Terms) -> float:
    """Profit given up against the floor, in currency; zero when the floor is met."""
    return max(0.0, FLOOR * revenue(t) - (revenue(t) - cost(t)))


def restores_floor(t: Terms) -> bool:
    return margin(t) >= FLOOR


CONVERSION = 0.3  # share of introduced firms that become customers (the Council's stated planning figure)


@dataclass(frozen=True, slots=True)
class Figures:
    """What a customer picture needs to value an exception, as the records and public sources state it."""

    annual_spend: float
    years: int
    churn_risk: float  # chance it moves to a rival if the request is refused
    introductions: int
    intro_spend: float  # annual telecom spend of each firm it introduces


def clv_uplift(f: Figures) -> float:
    """Margin kept over the remaining years by avoiding the churn the refusal would risk."""
    return f.churn_risk * f.annual_spend * f.years * FLOOR


def influence_value(f: Figures, conversion: float = CONVERSION) -> float:
    """Margin from the introduced firms that convert, over the remaining years."""
    return f.introductions * f.intro_spend * conversion * f.years * FLOOR
