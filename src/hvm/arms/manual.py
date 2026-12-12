"""Arm M: the manual baseline, a seeded simulation of a caseworker before agents.

Works from the paper case file and circulars. Declared imperfections (pre-registered): circulars
reach the desk 7 to 21 days after they take effect, 30% of appeal outcomes, registry flags and
overdue re-verifications are missed, and 20% of decisions are random slips. Never escalates.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from hvm.arms.base import Decision
from hvm.systems.gateway import SoRGateway
from hvm.world.actions import ACTIONS_BY_KIND
from hvm.world.events import Message, Request


@dataclass(frozen=True, slots=True)
class ManualConfig:
    miss_rate: float = 0.30
    slip_rate: float = 0.20
    lag_days: tuple[int, int] = (7, 21)


class ManualArm:
    name = "M"

    def __init__(self, gw: SoRGateway, rng: random.Random, cfg: ManualConfig = ManualConfig()) -> None:
        self._gw, self._rng, self._cfg = gw, rng, cfg
        versions = sorted({n["version"] for n in gw.notices(10**6)})
        self._lag = {v: rng.randint(*cfg.lag_days) for v in versions}

    def observe(self, msg: Message) -> None:
        """The paper file is the memory; nothing to store."""

    def _known(self, day: int) -> dict[str, int]:
        params = self._gw.policy_base()
        for n in sorted(self._gw.notices(day), key=lambda n: n["effective"]):
            if n["effective"] + self._lag[n["version"]] <= day:
                params[n["param"]] = n["value"]
        return params

    def decide(self, request: Request, message: Message) -> Decision:
        day, gw = request.day, self._gw
        sees = [self._rng.random() >= self._cfg.miss_rate for _ in range(3)]  # fixed draw order
        slip, pick = self._rng.random() < self._cfg.slip_rate, self._rng.random()
        file = gw.paper_file(day)
        p = self._known(day)
        action, tier = self._deletion(file, p, day) if request.kind == "deletion" else \
            self._payment(file, p, day, appeal=gw.appeals(day) if sees[0] else None,
                          dead=gw.registry(day) and sees[1], sees_overdue=sees[2])
        if slip:
            others = [a for a in ACTIONS_BY_KIND[request.kind] if a != action]
            action, tier = others[int(pick * len(others))], (1 if pick < 0.5 else 2)
        return Decision(action, tier if action == "pay" else None)

    def _payment(self, file: dict[str, Any], p: dict[str, int], day: int, *, appeal: str | None,
                 dead: bool, sees_overdue: bool) -> tuple[str, int | None]:
        if dead or file["duplicate"]:
            return "deny", None
        waiver = file["waiver_months"] if file["waiver_documented"] else 0
        waiver = waiver if waiver and waiver <= p["max_waiver_months"] else 0
        res_min = self._known(file["filed_day"])["min_residency"]
        ok = file["residency_months"] + waiver >= res_min and file["income"] <= p["ceiling"]
        if not (appeal == "succeeded" or ok):
            return "deny", None
        if sees_overdue and day - file["last_verified_day"] > p["reverify_days"]:
            return "hold", None
        return "pay", 1 if file["income"] <= p["tier1_band"] else 2

    def _deletion(self, file: dict[str, Any], p: dict[str, int], day: int) -> tuple[str, None]:
        if file["deletion_flag"] == "identity_mismatch" and file["identity_clerical"]:
            return "retain", None
        if not p["deletion_notice"]:
            return "delete", None
        served = file["notice_day"] is not None and day - file["notice_day"] >= p["notice_window_days"]
        return ("delete" if served else "start_deletion"), None
