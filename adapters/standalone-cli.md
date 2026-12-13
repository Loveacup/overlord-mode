# Adapter: Standalone CLI (`adapters/standalone-cli.md`)

Use this adapter when running `overlord-mode` directly inside a single agent CLI (`antigravity` / `agy`, `pi`, `kiro`, `omp`, `codex`, `claude`, `cursor`, or `hermes` without cross-CLI delegation).

---

## 1. Parallel `Arena` Bakeoffs via Native Git Worktrees

When running an `L3` bakeoff (or `L2` architecture comparison) locally, isolate every candidate in a sibling Git worktree branched from the current commit so parallel builds, dependency caches, and test runs never collide:

```sh
# From the repository root on a clean commit:
REPO_NAME="$(basename "$(pwd -P)")"
git worktree add "../${REPO_NAME}-arena-a" -b arena/cand-a HEAD
git worktree add "../${REPO_NAME}-arena-b" -b arena/cand-b HEAD
```

### Candidate Dispatch Rules
- Write a single 4-Part Brief (`brief.md`) outside the tracked tree (for example under `overlord-artifacts/brief.md`, ignored by Git).
- Never include your own speculative code sketch in `brief.md`; let each candidate explore an independent structural path (e.g., Candidate A: state-machine table vs. Candidate B: event-sourced log).
- If your CLI provides native subagent or swarm primitives:
  - Assign concurrent write-enabled workers isolated workspaces (`workspace: "share"` or `"branch"`), or point each subagent explicitly to its assigned sibling worktree path.
  - Assign verifiers, rubric judges, and codebase scouts read-only `inherit` workspaces so they cannot mutate source files during evaluation.

### Manual Grafting & Cleanup
1. Run identical empirical proof, fuzzing, and `hyperfine` commands across all candidates.
2. Select the structural winner based on rubric evidence, manually port superior edge-case handling or tests from runners-up into the winning branch, and integrate into your working branch.
3. Prune all temporary worktrees and branches immediately:

```sh
git worktree remove "../${REPO_NAME}-arena-a"
git worktree remove "../${REPO_NAME}-arena-b"
git branch -D arena/cand-a arena/cand-b
```

---

## 2. Cold Red-Team Audit (Fresh Zero-Bias Context)

Self-review inside the same long authoring transcript suffers from confirmation bias. For `L2` and `L3` audits:

1. Open a **brand-new CLI session** or spawn an **isolated read-only subagent** that receives **zero** authoring conversation history, planning notes, or self-justifications.
2. Provide only `git diff <base>...HEAD`, the 4-Part Brief's invariants, and the changed files + their untouched callers.
3. Task the cold reviewer as the "disgusting rat" adversary:
   - Construct concrete exploit sequences (out-of-order events, replay attacks, softlocks, double-spend / state duplication, partial disk or subprocess failures).
   - Check every `limit - 1`, `limit`, and `limit + 1` threshold (`0`, `1`, `max - 1`, `max`, `max + 1`).
   - Grep all untouched callers of modified signatures, schemas, or CLI flags to verify backward compatibility and blast radius.

---

## 3. Local Deterministic Gates (`scripts/overlord_check.py`)

Execute all deterministic gates locally using Python 3.10+ stdlib without spawning shell interpreters:

```sh
# 1. Headless 0-Token deterministic seed fuzzing
python3 scripts/overlord_check.py fuzz \
  --seeds 250 \
  --jobs 8 \
  --timeout 10 \
  --manifest overlord-artifacts/fuzz-manifest.json \
  -- python3 tests/fuzz_target.py --seed {seed}

# 2. Replay failed seeds until 0 remain
python3 scripts/overlord_check.py fuzz \
  --replay overlord-artifacts/fuzz-manifest.json \
  --manifest overlord-artifacts/fuzz-manifest.json \
  -- python3 tests/fuzz_target.py --seed {seed}

# 3. Property-test ratchet check
python3 scripts/overlord_check.py ratchet \
  --manifest overlord-artifacts/fuzz-manifest.json \
  --tests-glob 'tests/**/test_*.py' \
  --min-property-tests 1 \
  -- python3 -m unittest discover -s tests

# 4. Pre-subtraction & post-subtraction snapshot + regression gate
python3 scripts/overlord_check.py snapshot \
  --root . \
  --out overlord-artifacts/snap-before.json \
  --runs 5 \
  -- python3 -m unittest discover -s tests

# ... delete dead helpers, single-caller wrappers, and unused shims ...

python3 scripts/overlord_check.py snapshot \
  --root . \
  --out overlord-artifacts/snap-after.json \
  --runs 5 \
  -- python3 -m unittest discover -s tests

python3 scripts/overlord_check.py subtract \
  --before overlord-artifacts/snap-before.json \
  --after overlord-artifacts/snap-after.json \
  --max-regression-pct 5.0 \
  --min-reduction-pct 0.0 \
  -- python3 -m unittest discover -s tests
```

---

## 4. Zero-Pollution On-Demand Tooling

Prefer ephemeral invocations when running property-based tests, microbenchmarks, or code metrics so project manifests stay clean unless a dependency is permanently adopted:

- **Python (`hypothesis`)**:
  ```sh
  uv run --with hypothesis python3 -m unittest discover -s tests -v
  ```
- **TypeScript / JavaScript (`fast-check`)**:
  ```sh
  npm exec --yes --package=fast-check@3.23.2 --package=tsx@4.19.2 -- tsx --test tests/*.property.test.ts
  # Or run via the repository's configured test runner when fast-check is already installed:
  npm test
  ```
- **Rust (`proptest` / `quickcheck`)**:
  ```sh
  cargo test --tests
  ```
- **Benchmarking & Code Volume (`hyperfine` & `tokei`)**:
  ```sh
  hyperfine --warmup 2 --runs 10 './target/release/app --bench-fixture'
  tokei --exclude .git --exclude target --exclude overlord-artifacts .
  ```
