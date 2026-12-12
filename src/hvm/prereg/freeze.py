"""Pre-registration manifest: content hashes of prompts and frozen code, seeds, commits.

`--draft` writes a manifest that may be run on a dirty tree (frozen: false). `--lock` refuses
unless the repository is clean and the model revision is named; it writes the lock file that
unseals the test split. Nothing here tunes anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

import yaml

from hvm.decider.prompt import prompt_hashes

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments" / "a00_beyond_the_model"
LOCK = EXP / "prereg.lock.json"
LIBRARY = ROOT.parent / "agent-memory-core"
FROZEN_PACKAGES = ("world", "oracle", "generator", "faults", "systems", "harness", "arms", "decider")


def is_locked() -> bool:
    return LOCK.exists()


def _tree_hash(package: str) -> str:
    h = hashlib.sha256()
    for f in sorted((ROOT / "src" / "hvm" / package).rglob("*.py")):
        h.update(f.relative_to(ROOT).as_posix().encode() + f.read_bytes())
    return h.hexdigest()


def _git(repo: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def _repo_state(repo: Path) -> dict:
    return {"head": _git(repo, "rev-parse", "HEAD") or None,
            "dirty": bool(_git(repo, "status", "--porcelain"))}


def manifest() -> dict:
    prereg = yaml.safe_load((EXP / "prereg.yaml").read_text(encoding="utf-8"))
    return {
        "prereg_sha256": hashlib.sha256((EXP / "prereg.yaml").read_bytes()).hexdigest(),
        "prompts": prompt_hashes(),
        "code": {p: _tree_hash(p) for p in FROZEN_PACKAGES},
        "seeds": prereg["seeds"],
        "model": {"id": os.environ.get("LLM_MODEL"), "revision": os.environ.get("LLM_MODEL_REVISION"),
                  "temperature": os.environ.get("LLM_TEMPERATURE"), "seed": os.environ.get("LLM_SEED")},
        "repo": _repo_state(ROOT), "library": _repo_state(LIBRARY),
    }


def lock() -> dict:
    m = manifest()
    problems = [msg for ok, msg in [
        (not m["repo"]["dirty"] and m["repo"]["head"], "commit this repo first (clean tree)"),
        (m["model"]["id"] and m["model"]["revision"], "set LLM_MODEL and LLM_MODEL_REVISION"),
        (not m["library"]["dirty"] and m["library"]["head"], "agent-memory-core has uncommitted work"),
    ] if not ok]
    if problems:
        raise SystemExit("cannot lock: " + "; ".join(problems))
    LOCK.write_text(json.dumps({**m, "frozen": True}, indent=2), encoding="utf-8")
    return m


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--draft", action="store_true")
    g.add_argument("--lock", action="store_true")
    if ap.parse_args().lock:
        lock()
        print(f"locked: {LOCK}")
    else:
        out = EXP / "prereg.draft.json"
        out.write_text(json.dumps({**manifest(), "frozen": False}, indent=2), encoding="utf-8")
        print(f"draft written: {out}")
