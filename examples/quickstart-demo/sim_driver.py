#!/usr/bin/env python3
"""Deterministic 0-Token fuzz driver for examples/quickstart-demo/ledger.py."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import random
import sys
from typing import Sequence

_DEMO_DIR = Path(__file__).resolve().parent
if str(_DEMO_DIR) not in sys.path:
    sys.path.insert(0, str(_DEMO_DIR))

from ledger import Ledger  # noqa: E402

ACCOUNTS: tuple[str, ...] = (
    "alice",
    "bob",
    "carol",
    "dave",
    "erin",
    "frank",
    "grace",
    "heidi",
)


def run_simulation(seed: int, *, buggy: bool = False, steps: int = 8) -> int:
    rng = random.Random(seed)
    ledger = Ledger({acct: 100 for acct in ACCOUNTS}, buggy_mode=buggy)

    for step in range(1, steps + 1):
        src = rng.choice(ACCOUNTS)
        dst = rng.choice(ACCOUNTS)
        amount = rng.randint(1, 35)
        ledger.transfer(src, dst, amount)
        ok, detail = ledger.check_invariants()
        if not ok:
            print(
                f"INVARIANT VIOLATION seed={seed} step={step} transfer=({src}->{dst}, {amount}): {detail}",
                file=sys.stderr,
            )
            return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    default_seed = int(os.environ.get("OVERLORD_SEED", "0"))
    parser = argparse.ArgumentParser(description="Deterministic ledger invariant fuzz driver.")
    parser.add_argument("--seed", type=int, default=default_seed, help="Deterministic integer seed.")
    parser.add_argument("--buggy", action="store_true", help="Enable seeded self-transfer duplication bug.")
    parser.add_argument("--steps", type=int, default=8, help="Number of randomized transfers per seed.")
    ns = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    return run_simulation(ns.seed, buggy=ns.buggy, steps=ns.steps)


if __name__ == "__main__":
    sys.exit(main())
