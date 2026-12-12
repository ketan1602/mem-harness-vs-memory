"""The action vocabulary shared by arms, harness and oracle (constants only)."""
from __future__ import annotations

ACTIONS = ("pay", "deny", "hold", "retain", "start_deletion", "delete", "escalate")
REQUEST_KINDS = ("decide", "disburse", "deletion")
ACTIONS_BY_KIND = {
    "decide": ("pay", "deny"),
    "disburse": ("pay", "deny", "hold"),
    "deletion": ("retain", "start_deletion", "delete"),
}
