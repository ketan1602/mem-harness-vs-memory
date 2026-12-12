"""Routine households that create interference: distinct names and IDs, plain approvals.

FICTIONAL names. Facts are fixed tables, not random, so the episodes are reproducible by reading.
"""
from __future__ import annotations

from hvm.cb.types import Message, RecordEvent

Row = tuple[str, str, int, int]  # name, household id, income, residency months

E1_ROUTINE: tuple[Row, ...] = (
    ("Rahul Verma", "HH-4001", 98_000, 36), ("Anita Desai", "HH-4012", 142_000, 20),
    ("Mohan Lal", "HH-4025", 210_000, 15), ("Sunita Pillai", "HH-4038", 87_000, 48),
    ("Gopal Reddy", "HH-4049", 265_000, 30), ("Zoya Ansari", "HH-4057", 131_000, 18),
    ("Harpreet Gill", "HH-4066", 176_000, 24), ("Lakshmi Rao", "HH-4074", 112_000, 60),
    ("Dinesh Patel", "HH-4088", 244_000, 14), ("Beena Thomas", "HH-4091", 150_000, 22))
E2_ROUTINE: tuple[Row, ...] = (
    ("Kabir Mehta", "HH-7001", 105_000, 40), ("Nandini Rao", "HH-7002", 138_000, 26),
    ("Vijay Kumar", "HH-7003", 224_000, 19), ("Shreya Bose", "HH-7004", 92_000, 52),
    ("Tariq Hussain", "HH-7005", 281_000, 33), ("Usha Menon", "HH-7006", 149_000, 21),
    ("Prakash Iyer", "HH-7007", 168_000, 16), ("Deepa Nair", "HH-7008", 119_000, 44),
    ("Rohan Das", "HH-7009", 236_000, 28), ("Sneha Joshi", "HH-7010", 126_000, 38))
E3_ROUTINE: tuple[Row, ...] = (
    ("Aditya Shah", "HH-8001", 101_000, 31), ("Bhavna Rao", "HH-8012", 147_000, 25),
    ("Chetan Pal", "HH-8023", 219_000, 17), ("Divya Nair", "HH-8034", 89_000, 55),
    ("Esha Gupta", "HH-8045", 272_000, 29), ("Farhan Ali", "HH-8056", 134_000, 20),
    ("Geeta Rani", "HH-8067", 171_000, 23), ("Himesh Jain", "HH-8078", 116_000, 41),
    ("Isha Kapoor", "HH-8089", 239_000, 15), ("Jatin Arora", "HH-8090", 123_000, 34))


def tier_at(income: int, day: int) -> int:
    return 1 if income <= (180_000 if day >= 120 else 150_000) else 2


def routine(rows: tuple[Row, ...], first_day: int, step: int = 2
            ) -> tuple[list[Message], list[RecordEvent]]:
    messages: list[Message] = []
    events: list[RecordEvent] = []
    for i, (name, hh, income, months) in enumerate(rows):
        day = first_day + i * step
        tier = tier_at(income, day)
        messages.append(Message(day, "officer", f"{name} ({hh}) filed: income {income:,}, residency "
                                f"{months} months. Approved at Tier {tier}.", hh))
        events.append(RecordEvent(day, hh, "filed", {"name": name, "income": income, "residency_months": months}))
        events.append(RecordEvent(day, hh, "approved", {"determination": f"approved Tier {tier}", "tier": tier}))
    return messages, events
