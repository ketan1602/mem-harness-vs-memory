"""JSONL artifacts for runs."""
from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from hvm.run.driver import RunRecord

_TUPLES = ("recalled", "premises", "tools_called")


def write_jsonl(path: Path, records: Iterable[RunRecord]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r.to_json()) + "\n")
            n += 1
    return n


def read_jsonl(path: Path) -> list[RunRecord]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = json.loads(line)
        out.append(RunRecord(**{k: (tuple(v) if k in _TUPLES else v) for k, v in raw.items()}))
    return out
