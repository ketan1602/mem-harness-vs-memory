"""Run an experiment. The test split refuses to run until the pre-registration is locked."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from hvm.decider.client import load_config
from hvm.decider.env import load_dotenv
from hvm.generator.build import generate
from hvm.harness.provider import HostedModelProvider
from hvm.log import COUNTERS, configure_logging
from hvm.prereg.freeze import is_locked
from hvm.run.driver import run_scenario
from hvm.run.io import write_jsonl


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--experiment", required=True, choices=("e1", "e2", "dev"))
    p.add_argument("--split", default="dev", choices=("dev", "test"))
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--fault-profile", default="launch", choices=("launch", "mature"))
    p.add_argument("--arms", default="M,B+")
    p.add_argument("--repeats", type=int, default=2)
    p.add_argument("--unseal-test", action="store_true", help="deliberately run the test split")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    load_dotenv()
    unsealed = a.unseal_test or is_locked()
    if a.split == "test" and not unsealed:
        raise SystemExit("the test split is sealed: pass --unseal-test to run it on purpose")
    configure_logging(os.environ.get("LOG_LEVEL", "INFO"))
    arms = a.arms.split(",")
    cfg = load_config(os.environ) if "B+" in arms else None
    scenarios = generate(a.experiment, a.split, a.seed, allow_test=unsealed)
    providers = {rep: HostedModelProvider(cfg, seed_offset=rep) for rep in range(a.repeats)} if cfg else {}
    runs = [run_scenario(s, arm, rep, a.seed, providers.get(rep), a.fault_profile)
            for s in scenarios for arm in arms for rep in range(1 if arm == "M" else a.repeats)]
    print(f"wrote {write_jsonl(a.out, runs)} runs; counters={dict(COUNTERS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
