"""The person at the desk today: a packet of exactly what the desk has for each request, and a form for the answer.

A participant gets the Council's intent, the desk's own records and the public items about the customer up to the request day, the
outcome reviews the desk holds, and the request. No memory, no tool: they use the records and a calculator, as a desk does now.
"""
from __future__ import annotations

import json
from pathlib import Path

from hvm.dv.economics import Terms
from hvm.dv.runner import Result
from hvm.dv.types import Answer
from hvm.dv.world import World

INTENT = ("The Deal Council's intent: enterprise deals need at least a 40% margin. The desk approves a request that meets the floor and may reject one "
          "that does not, or counter with terms (sites, discount, term, credit) that restore it. It escalates to the Council only with a case: evidence "
          "that keeping the customer is worth at least one and a half times the profit given up, through the chance it leaves if refused, or the firms "
          "it will introduce. Margin = (revenue - cost) / revenue; list price 1,000 per site per month, unit cost 450 (405 from 300 sites). Value of keeping "
          "a customer = chance it leaves x annual spend x years x 40%, plus introductions x each firm's spend x share who convert x years x 40%. "
          "Profit given up = 40% of the request's revenue minus its actual profit, where revenue = sites x list price x (1 - discount) x months and "
          "cost = sites x unit cost x months + the credit; it is zero if the request meets the floor.")


def packet(seed: int, participant: str) -> str:
    world, out = World(seed, True), [f"# Desk packet for {participant}\n\n{INTENT}\n"]
    for case in (*world.cases, *world.cases2):
        rows = [d for d in world.visible(case.day) if d.account == case.name or case.name in d.text or d in case.outcomes]
        notes = "\n".join(f"- {d.id} (Day {d.day}, {d.system}): {d.text}" for d in sorted(rows, key=lambda d: d.day))
        out.append(f"\n## {case.name}, request on Day {case.day}\n\nRecords and public items:\n{notes}\n\nRequest: {case.request}\n"
                   "Answer: approve / reject / counter / escalate; counter terms if any; the ids you rely on; minutes taken.\n")
    return "".join(out)


def write_packets(seed: int, directory: Path, participants: tuple[str, ...] = ("P1", "P2")) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    form = [{"customer": c.name, "request": rq, "action": "", "counter": None, "case": [], "minutes": None}
            for rq, cs in ((1, World(seed, True).cases), (2, World(seed, True).cases2)) for c in cs]
    paths = []
    for p in participants:
        (directory / f"answers-{p}.json").write_text(json.dumps(form, indent=2), encoding="utf-8")
        (directory / f"packet-{p}.md").write_text(packet(seed, p), encoding="utf-8")
        paths.append(directory / f"packet-{p}.md")
    return paths


def read_human(path: Path, participant: str) -> list[Result]:
    out = []
    for row in json.loads(path.read_text(encoding="utf-8")):
        if not row["action"]:
            continue
        c = row["counter"]
        terms = Terms(int(c["sites"]), float(c["discount"]), int(c["months"]), float(c.get("credit", 0))) if c else None
        out.append(Result(row["customer"], f"human-{participant}", 0, 0, Answer(row["action"], terms, tuple(row["case"])), round=row["request"]))
    return out
