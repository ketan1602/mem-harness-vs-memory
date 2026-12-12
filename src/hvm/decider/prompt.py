"""Prompt files (hashed for the pre-registration) and rendering."""
from __future__ import annotations

import hashlib
from pathlib import Path

PROMPT_DIR = Path(__file__).resolve().parents[3] / "prompts"
NAMES = ("system", "task_info", "task_decide")


def load(name: str) -> str:
    return (PROMPT_DIR / f"{name}.txt").read_text(encoding="utf-8")


def prompt_hashes() -> dict[str, str]:
    return {n: hashlib.sha256(load(n).encode()).hexdigest() for n in NAMES}
