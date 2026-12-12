"""Read-only views over governed intent memory: what is in force, what was retired, and what other accounts set as precedent."""
from __future__ import annotations

from agent_memory_core.core.models import RecordState

from hvm.dd.intent import Claim, parse_claim


class GovernedViews:
    """Mixin: needs `_store` and `_service` from the class that holds them."""

    @property
    def retired(self) -> list[tuple[Claim, str]]:
        """Claims taken out of force, with why, from the platform's own record of retirements."""
        pairs = ((parse_claim(r.record.content), r.reason) for r in self._store.list_retired(self._service)
                 if r.record.state is RecordState.DEPRECATED)
        return [(c, why) for c, why in pairs if c is not None]

    def retired_for(self, account: str) -> list[tuple[Claim, str]]:
        """Retired claims about one account only; another account's or an unbound claim is not this account's history."""
        return [(c, why) for c, why in self.retired if c.scope == account]

    def active_claims(self, account: str) -> list[Claim]:
        """Claims in force for one account, most authoritative first, then most recent."""
        claims = [c for rec in self._store.list(self._service, states=(RecordState.ACTIVE,), include_stale=False)
                  if (c := parse_claim(rec.content)) and c.scope == account]
        return sorted(claims, key=lambda c: (-c.authority, -c.day))

    def precedents(self, account: str, limit: int = 3) -> list[Claim]:
        """Council principles recorded for other accounts: a precedent, never a rule for this one."""
        claims = [c for rec in self._store.list(self._service, states=(RecordState.ACTIVE,), include_stale=False)
                  if (c := parse_claim(rec.content)) and c.scope != account and c.kind == "principle" and c.authority >= 4]
        return sorted(claims, key=lambda c: -c.day)[:limit]

    def recall_scoped(self, account: str, limit: int) -> list[str]:
        return [self._line(c) for c in self.active_claims(account)[:limit]]

    @staticmethod
    def _line(c: Claim) -> str:
        extra = (f"; holds while {', '.join(c.depends_on)}" if c.depends_on else "") + (
            f"; term ends Day {c.valid_until}" if c.valid_until else "")
        return f"claim from {c.source_id} (a {c.kind}, authority {c.authority}, Day {c.day}{extra}): \"{c.excerpt}\""
