# 10-Second Quickstart Demo (`examples/quickstart-demo/`)

Experience the complete `overlord-mode` deterministic gate loop (`fuzz` -> `--replay` -> `ratchet` -> `snapshot` / `subtract`) in ~10 seconds using pure Python 3.10+ stdlib (zero third-party dependencies required).

## What This Fixture Demonstrates
- `ledger.py`: A balance-conservation `Ledger` enforcing two core invariants (every balance `>= 0`, total supply strictly conserved). When `--buggy` is enabled, a self-transfer (`src == dst`) duplicates funds out of thin air.
- `sim_driver.py`: A `0-Token` headless deterministic seed driver reading `--seed` / `OVERLORD_SEED`.
- `test_ledger.py`: A `unittest` suite containing a `@given(...)` property test (uses `hypothesis` when installed, or a built-in stdlib deterministic `@given` fallback when absent).

## Exact 10-Second Walkthrough

Run from the `overlord-mode` repository root:

```sh
# 1. Sweep 20 seeds against --buggy (exits 1 and records failing seeds into manifest)
python3 scripts/overlord_check.py fuzz \
  --seeds 20 \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --buggy --seed {seed}

# 2. Replay ONLY the historical failing seeds against the fixed ledger (exits 0, moves seeds to resolved_seeds)
python3 scripts/overlord_check.py fuzz \
  --replay overlord-artifacts/demo-fuzz.json \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# 3. Verify ratchet cleanliness, replay seeds, and authentic @given property-test marker (exits 0)
python3 scripts/overlord_check.py ratchet \
  --manifest overlord-artifacts/demo-fuzz.json \
  --root examples/quickstart-demo \
  --tests-glob 'test_*.py' \
  --min-property-tests 1 \
  --verify-cmd python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# 4. Run the demo unit & property-test suite directly
python3 -m unittest discover -s examples/quickstart-demo -v

# 5. Snapshot LOC + benchmark latency and verify zero regression via subtract
python3 scripts/overlord_check.py snapshot \
  --root examples/quickstart-demo \
  --out overlord-artifacts/demo-before.json \
  --no-tokei \
  --runs 3 \
  -- python3 -m unittest discover -s examples/quickstart-demo

python3 scripts/overlord_check.py snapshot \
  --root examples/quickstart-demo \
  --out overlord-artifacts/demo-after.json \
  --no-tokei \
  --runs 3 \
  -- python3 -m unittest discover -s examples/quickstart-demo

python3 scripts/overlord_check.py subtract \
  --before overlord-artifacts/demo-before.json \
  --after overlord-artifacts/demo-after.json \
  --max-regression-pct 25.0 \
  -- python3 -m unittest discover -s examples/quickstart-demo
```
