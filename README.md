# overlord-mode

[English](./README.md) | [简体中文](./README.zh-CN.md)

**Tiered Adversarial Engineering & High-Compression Domain Taste Skill for AI Coding Agents**

`overlord-mode` is an open-source, MIT-licensed cross-host agent skill that replaces single-pass "looks good to me" code generation with proportional empirical rigor: tiered verification (`L1` / `L2` / `L3`), isolated parallel `Arena` worktree bakeoffs, `0-Token` deterministic seed fuzzing, permanent property-test ratchets, post-green code subtraction, and high-compression domain taste cards.

---

## Why `overlord-mode`?

Most AI engineering failures fall into three predictable traps:
1. **Confirmation-biased patching**: Sinking endless turns fixing a structurally flawed first draft instead of comparing isolated candidates and grafting the strongest mechanisms.
2. **Token-heavy synthetic testing**: Burning concurrent LLM tokens to simulate traffic instead of driving real binaries with deterministic `0-Token` seed harnesses and property-based ratchets.
3. **Post-feature code bloat & genre clashes**: Stacking contradictory design mechanisms or leaving single-caller wrappers and dead compatibility shims behind after tests turn green.

`overlord-mode` gives any standalone CLI, cross-CLI fleet, or multi-agent IDE workspace a disciplined adversarial loop backed by a zero-dependency Python 3.10+ verification CLI (`scripts/overlord_check.py`).

---

## Intensity Tiers (`L1` / `L2` / `L3`)

| Tier | Name | When to Use | Required Proof |
| :--- | :--- | :--- | :--- |
| **`L1`** | **Default / Lean** | Routine features, small bug fixes, low blast radius | Single-path build + real process boot, live input execution, and read-back verification. Zero extra ceremony or speculative abstractions. |
| **`L2`** | **Adversarial Ratchet** | Stateful logic, parsers, concurrency, protocols, regressions | Explicit invariant extraction + permanent property-test ratchet + `0-Token` deterministic seed fuzzing + cold red-team ("disgusting rat") audit + post-green subtraction. |
| **`L3`** | **Full Overlord** | Ambiguous `0->1` architecture, high-stakes core systems | Multi-worktree parallel `Arena` bakeoff (heterogeneous judging, manual mechanism grafting, branch pruning) + formal/bounded invariant checking (`TLA+` / `Lean` / exhaustive state proof) + large-scale seed sweeps + `hyperfine` profiling + aggressive subtraction. |

---

## Six Core Adversarial Loops

1. **Parallel `Arena` Bakeoff & Graft**: Run `2–4` independent candidates in isolated Git worktrees from a neutral 4-Part Brief, score against an explicit rubric, graft winning mechanisms manually, and prune losing branches.
2. **`0-Token` Headless Deterministic Fuzzing & Replay Seeds**: Drive target commands across seed ranges (`OVERLORD_SEED` / `{seed}`), record crashes and bounded process-group timeouts into a JSON replay manifest, and iterate via `--replay` until zero failures remain.
3. **Degenerate Strategy & Griefing Red-Team Audit**: Audit from a fresh, zero-history context (ideally a different model family) hunting softlocks, duplication exploits, `limit ± 1` boundary cliffs, and untouched-caller collateral breakage.
4. **Implicit Invariant Extraction & Formal Verification**: Turn unstated conservation, monotonicity, idempotency, and liveness assumptions into runtime assertions (`L2`) or formal `TLA+` / `Lean` / bounded model proofs (`L3`).
5. **Property-Test Ratchet**: Convert every non-trivial defect into a generative property test (`hypothesis`, `fast-check`, `proptest`, `quickcheck`, `rapid`) enforced by `overlord_check.py ratchet`.
6. **Empirical Boot & Drive + Post-Green Subtraction**: Prove behavior against the real running system, snapshot baseline LOC and benchmark latency, delete dead wrappers/shims, and enforce non-regression via `overlord_check.py subtract`.

---

## Installation & Cross-Host Quickstart

Clone `Loveacup/overlord-mode` into your agent runtime's skills directory:

```sh
git clone https://github.com/Loveacup/overlord-mode.git overlord-mode
```

`SKILL.md` uses progressive disclosure — your agent loads **only one** host adapter and **only one** domain taste card per task:

- **Standalone CLIs (`agy`, `pi`, `kiro`, `omp`, `codex`, `claude`, `cursor`, `hermes`)**: [`adapters/standalone-cli.md`](./adapters/standalone-cli.md)
- **Hermes & Cross-CLI Fleets (`call-cli` v2 / `@botiverse/oar`)**: [`adapters/hermes-call-cli.md`](./adapters/hermes-call-cli.md)
- **Orca Multi-Bot & Worker Workspaces (`orca orchestration`)**: [`adapters/orca-bots.md`](./adapters/orca-bots.md)

### Domain Taste Primitive Cards
Each card pairs crisp 1-sentence engineering definitions with explicit **Genre / Trade-off Conflict Warnings** and a **Pairing & Conflict Matrix**:
- [`references/taste-primitives/software-and-ui.md`](./references/taste-primitives/software-and-ui.md) — Systems & Product UI (13 primitives)
- [`references/taste-primitives/game-and-simulation.md`](./references/taste-primitives/game-and-simulation.md) — Game Feel, Spatial Design & Economy Simulation (28 primitives)
- [`references/taste-primitives/visual-and-infographics.md`](./references/taste-primitives/visual-and-infographics.md) — Diagrams, Dashboards & Infographics (12 primitives)
- [`references/taste-primitives/writing-and-social.md`](./references/taste-primitives/writing-and-social.md) — Technical Writing, RFCs & Social Threads (10 primitives)
- [`references/taste-primitives/cad-and-3d-printing.md`](./references/taste-primitives/cad-and-3d-printing.md) — Parametric CAD & FDM/SLA 3D Printing (12 primitives)

---

## Deterministic Verification CLI (`scripts/overlord_check.py`)

`scripts/overlord_check.py` requires only Python 3.10+ standard library modules, executes all subprocesses with `shell=False` and owned process-group timeout teardown, writes JSON receipts atomically, and fails closed (`exit 2`) on malformed schemas or arguments.

### 1. `fuzz` — Deterministic Seed Sweeps & Failure Replay
```sh
# Sweep 100 seeds across 8 worker threads with a 5s per-seed process-group timeout
./scripts/overlord_check.py fuzz \
  --seeds 100 \
  --jobs 8 \
  --timeout 5.0 \
  --manifest overlord-artifacts/fuzz.json \
  -- python3 tests/sim_driver.py --seed {seed}

# Replay only historical failing seeds and promote fixed seeds to resolved_seeds
./scripts/overlord_check.py fuzz \
  --replay overlord-artifacts/fuzz.json \
  --manifest overlord-artifacts/fuzz.json \
  -- python3 tests/sim_driver.py --seed {seed}
```

### 2. `ratchet` — Replay Cleanliness & Property-Test Enforcement
```sh
./scripts/overlord_check.py ratchet \
  --manifest overlord-artifacts/fuzz.json \
  --root . \
  --tests-glob 'tests/**/test_*.py' \
  --min-property-tests 2 \
  -- python3 -m unittest discover -s tests
```

### 3. `snapshot` & `subtract` — Post-Green Code Subtraction Gate
```sh
# Capture pre-cleanup LOC (via tokei or pure-Python fallback) + median latency
./scripts/overlord_check.py snapshot \
  --root . \
  --out overlord-artifacts/before.json \
  --runs 5 \
  -- python3 -m unittest discover -s tests

# Remove dead helpers and single-caller indirection, then capture post-cleanup snapshot
./scripts/overlord_check.py snapshot \
  --root . \
  --out overlord-artifacts/after.json \
  --runs 5 \
  -- python3 -m unittest discover -s tests

# Enforce exact Decimal LOC non-bloat, passing tests, and <= 5.0% latency regression
./scripts/overlord_check.py subtract \
  --before overlord-artifacts/before.json \
  --after overlord-artifacts/after.json \
  --max-regression-pct 5.0 \
  --min-reduction-pct 0.0 \
  -- python3 -m unittest discover -s tests
```

### Running the Self-Test Suite
```sh
python3 -m unittest discover -s tests -v
```

---

## Repository Layout

```text
overlord-mode/
├── LICENSE                                         # MIT License
├── README.md                                       # English documentation
├── README.zh-CN.md                                 # Simplified Chinese documentation
├── SKILL.md                                        # Core tiered skill & routing contract
├── adapters/
│   ├── standalone-cli.md                           # Native Git worktree & single-CLI guide
│   ├── hermes-call-cli.md                          # Cross-CLI multi-vendor call-cli v2 guide
│   └── orca-bots.md                                # Orca multi-role & paired-host guide
├── references/
│   └── taste-primitives/
│       ├── software-and-ui.md                      # Distributed systems & UI taste card
│       ├── game-and-simulation.md                  # 28 game & simulation primitives
│       ├── visual-and-infographics.md              # Diagrams & quantitative visual design
│       ├── writing-and-social.md                   # Technical prose & argument structure
│       └── cad-and-3d-printing.md                  # Parametric CAD & additive manufacturing
├── scripts/
│   └── overlord_check.py                           # Python 3.10+ stdlib verification CLI
└── tests/
    ├── __init__.py                                 # Test package marker
    └── test_overlord_check.py                      # Comprehensive unittest verification suite
```

---

## Acknowledgments

Inspired by Lauren Tan (`@potetotes`) and her open-source work on adversarial engineering workflows and high-compression domain-jargon prompting. All prose, adapters, taste cards, and verification tooling in `overlord-mode` are independently authored from scratch.

---

## License

Released under the [MIT License](./LICENSE). Copyright (c) 2026 Alex Cai.
