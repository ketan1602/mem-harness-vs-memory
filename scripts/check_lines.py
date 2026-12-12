"""Fail if any source file exceeds 150 non-blank, non-comment lines."""
import sys
from pathlib import Path

LIMIT = 150
bad = []
for f in Path("src").rglob("*.py"):
    n = sum(1 for line in f.read_text().splitlines() if line.strip() and not line.strip().startswith("#"))
    if n > LIMIT:
        bad.append((f, n))
for f, n in bad:
    print(f"{f}: {n} lines")
sys.exit(1 if bad else 0)
