"""The v3 world: four accounts' documents in one archive, split into the desk's own systems and public sources."""
from __future__ import annotations

from hvm.dv.gen import generate
from hvm.dv.gen_o import generate as generate_outcomes
from hvm.dv.gen_o import generate_round2
from hvm.dv.types import CORPUS, INTERNAL, AccountCase, Doc


class World:
    def __init__(self, seed: int, outcomes: bool = False) -> None:
        self.outcomes = outcomes
        self.cases: tuple[AccountCase, ...] = (generate_outcomes if outcomes else generate)(seed)
        self.cases2: tuple[AccountCase, ...] = generate_round2(seed, self.cases) if outcomes else ()  # the same accounts asking again
        every = {d.id: d for c in (*self.cases, *self.cases2) for d in (*c.docs, *c.outcomes)}
        self.docs: tuple[Doc, ...] = tuple(sorted(every.values(), key=lambda d: (d.day, d.id)))
        self.by_id = {d.id: d for d in self.docs}
        self.names = tuple(c.name for c in self.cases)

    def visible(self, day: int, systems: tuple[str, ...] = INTERNAL + CORPUS) -> list[Doc]:
        return [d for d in self.docs if d.day <= day and d.system in systems]

    def circulated(self, day: int) -> list[Doc]:
        """What reaches the desk as it happens: its own systems. Public sources are reached only by research."""
        return self.visible(day, INTERNAL)

    def subject_of(self, doc: Doc) -> str:
        """What a record is about: its account, the director an outcome note judges, or the introductions topic."""
        if doc.cue == "intro_outcome":
            return "introductions"
        if doc.cue.startswith("outcome") and doc.director:
            return doc.director
        return self.account_of(doc)

    def account_of(self, doc: Doc) -> str:
        return doc.account or next((n for n in self.names if n in doc.text), "")
