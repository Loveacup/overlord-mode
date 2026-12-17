---
name: overlord-mode
license: MIT
allowed-tools: Read, Grep, Glob, Bash, Edit, Write
permissions:
  - env
  - file_read
  - file_write
  - shell
description: >-
  Tiered adversarial engineering framework (L1/L2/L3) for high-reliability systems,
  creative works, and multi-agent architectures. Activate when selecting execution
  rigor, running parallel Arena worktree bakeoffs, executing 0-Token deterministic
  seed fuzzing, enforcing permanent property-test ratchets, extracting and proving
  system invariants, gating post-green code subtraction, or routing across
  standalone CLIs, Hermes call-cli fleets, and Orca multi-bot workspaces.
---

# Overlord Mode — Tiered Adversarial Engineering

`overlord-mode` scales engineering verification proportionally to risk and ambiguity without burning LLM tokens on synthetic traffic or bureaucratic ceremony. Pick the lowest intensity tier (`L1`, `L2`, or `L3`) whose invariants guarantee correctness, load **one** host adapter and **one** domain taste card on demand, and prove every claim empirically.

## 1. Intensity Tiers (`L1` / `L2` / `L3`)

**At every tier**, keep caller interfaces stable. Each module defines defaults for its models, other dependencies, environment and policies. Expose only the parameters that vary, without adding a configuration layer.

- **Decision calls**, including lightweight classification, default to a model group with dynamic membership. Never pin members or call them directly and automatically. Use explicit adapters only where standalone deployments require them. Preserve response provenance, per-field probabilities, safety thresholds, timeout handling and tenant isolation. If access is denied or the service is manually disabled, stop immediately and report it.
- **Other LLM calls** inherit the main agent’s model unless the user selects another. Keep overrides local to the module. Fall back to the main agent only when available and permitted. Without a host, require an explicit model.

| Tier | Mode | Scope & Trigger | Mandatory Adversarial Gates |
| :--- | :--- | :--- | :--- |
| **`L1`** | **Default / Lean** | Routine features, localized fixes, low-blast-radius edits | Single-path implementation; real process boot, live execution, and read-back empirical proof; zero ceremony, zero speculative abstractions, zero unrequested wrappers. |
| **`L2`** | **Adversarial Ratchet** | Stateful logic, parsers, concurrency, protocols, regressions | Explicit core invariant extraction; every non-trivial bug locked into a permanent property-test ratchet; `0-Token` headless deterministic seed fuzzing; cold red-team degenerate/griefing ("disgusting rat") audit; post-green code subtraction. |
| **`L3`** | **Full Overlord** | High-ambiguity `0->1` designs, subtle distributed systems, high-stakes releases | Isolated multi-worktree parallel `Arena` bakeoff (explicit rubric, heterogeneous cross-judging, manual mechanism grafting, branch pruning); formal/bounded model checking (`TLA+`, `Lean`, or exhaustive state-space proof with counterexamples); large-scale deterministic seed fuzzing (offloadable to idle CPU hosts); `hyperfine` profiling; aggressive post-green subtraction. |

## 2. Six Host-Agnostic Core Adversarial Loops

### Loop 1 — Parallel `Arena` Bakeoff & Graft
When `0->1` architecture or design trade-offs are ambiguous, do not sink cost patching a weak first draft:
- Spawn `2–4` independent candidates in isolated Git worktrees or workspaces using an identical brief free of author bias.
- Score surviving candidates against an explicit rubric using a heterogeneous reviewer.
- Manually graft winning mechanisms from runners-up into the champion branch, then delete losing worktrees and branches cleanly.

### Loop 2 — `0-Token` Headless Deterministic Fuzzing & Replay Seeds
Never spend concurrent LLM tokens pretending to be stress-test load:
- Drive real target processes with deterministic out-of-order, fault-injection, and boundary scripts via `python3 scripts/overlord_check.py fuzz`.
- Every crash, non-zero exit, or process-group timeout is captured into a versioned JSON replay manifest (`OVERLORD_SEED` / `{seed}`).
- Fix defects against `--replay <manifest.json>` until 100% of historical failure seeds turn green.

### Loop 3 — Degenerate Strategy & Griefing Red-Team Audit
Review the artifact from a fresh, unprimed context acting as the most adversarial user ("disgusting rat"):
- Hunt softlocks, item/state duplication, degenerate dominant strategies, resource exhaustion, and partial-failure corruption.
- Probe every `limit - 1`, `limit`, and `limit + 1` cliff plus empty, zero, negative, and Unicode/metacharacter inputs.
- Trace untouched callers and consumers of modified interfaces to catch silent collateral breakage.

### Loop 4 — Implicit Invariant Extraction & Formal Verification
Surface unstated laws that the code assumes to be true:
- Extract conservation laws, monotonic counters, idempotency, statechart legality, deadlock freedom, and privilege boundaries.
- For `L2`, assert invariants continuously at runtime and inside fuzz harnesses; for `L3`, encode state transitions in `TLA+`, `Lean`, or a bounded exhaustive model checker to obtain either a proof or a minimal counterexample trace.

### Loop 5 — Property-Test Ratchet
Never close a non-trivial bug with a single hard-coded point example:
- Convert every discovered failure class into a permanent generative property test (`hypothesis`, `fast-check`, `proptest`, `quickcheck`, `rapid`).
- Enforce ratchet integrity via `python3 scripts/overlord_check.py ratchet --manifest <replay.json> --tests-glob '<glob>'` so future edits and parallel workers cannot regress.

### Loop 6 — Empirical Boot & Drive + Post-Green Subtraction
Compiling, type-checking, or passing mocked unit tests does not prove software works:
- Boot the real binary, service, UI, or build pipeline, feed real inputs, and read back actual outputs/logs/frames.
- Once green, record a baseline with `python3 scripts/overlord_check.py snapshot`, delete dead branches, single-caller indirection, and compatibility shims, and gate the diff with `python3 scripts/overlord_check.py subtract` so LOC drops or holds steady while tests pass and benchmarks do not regress.

## 3. High-Leverage 4-Part Brief Protocol

Structure every candidate dispatch, self-execution spec, or review packet into four compact blocks (never paste your own half-baked solution into a candidate or reviewer brief):

1. **Goal & Tier**: Concrete user-visible outcome, hard constraints, and active tier (`L1` | `L2` | `L3`).
2. **Domain Taste Primitives**: Exact primitives activated from one domain card plus explicit trade-off exclusions (mechanisms intentionally rejected because they clash).
3. **Invariants & Empirical Proof Commands**: Non-negotiable system laws and exact shell commands (`shell=False` safe) to boot, drive, fuzz, and benchmark the artifact.
4. **Red-Team Degenerate Attack Surface**: Primary griefing vectors, `limit ± 1` boundary cliffs, failure-injection targets, and untouched callers requiring blast-radius verification.

## 4. Deterministic Verification CLI (`scripts/overlord_check.py`)

Pure Python 3.10+ stdlib gatekeeper (`shell=False`, process-group timeout cleanup, atomic JSON receipts, fail-closed exit `2` on invalid inputs):

```sh
# 0. Check L1/L2/L3 tool & CLI readiness (read-only) or scaffold project config
python3 scripts/overlord_check.py doctor --project . --json
python3 scripts/overlord_check.py init --root . --tier L2 --domain software-and-ui --dry-run

# 1. Run 0-Token deterministic seed sweep and record failures
python3 scripts/overlord_check.py fuzz --seeds 200 --jobs 8 --timeout 5 \
  --manifest <fuzz-manifest.json> -- python3 <sim-harness.py> --seed {seed}

# 2. Replay only failed seeds and move fixed seeds into resolved_seeds
python3 scripts/overlord_check.py fuzz --replay <fuzz-manifest.json> \
  --manifest <fuzz-manifest.json> -- python3 <sim-harness.py> --seed {seed}

# 3. Verify replay cleanliness + authentic property-test markers
python3 scripts/overlord_check.py ratchet --manifest <fuzz-manifest.json> \
  --tests-glob 'tests/**/test_*.py' --min-property-tests 2

# 4. Snapshot LOC + median benchmark latency, subtract bloat, and enforce regression gates
python3 scripts/overlord_check.py snapshot --root . --out <before-snap.json> \
  --runs 5 -- python3 -m unittest
python3 scripts/overlord_check.py snapshot --root . --out <after-snap.json> \
  --runs 5 -- python3 -m unittest
python3 scripts/overlord_check.py subtract --before <before-snap.json> \
  --after <after-snap.json> --max-regression-pct 5.0 -- python3 -m unittest
```

## 5. On-Demand Routing Table (Strict Progressive Disclosure)

To protect context window focus, load **at most one** host adapter and **at most one** domain taste card per task:

### Onboarding & Setup (Load ONLY When Configuring)
| Intent | Playbook File | When to Load |
| :--- | :--- | :--- |
| Interactive Setup, Readiness Check & Onboarding | `setup/GUIDED-SETUP.md` | User asks to install, configure, initialize project settings, or run `doctor` for `overlord-mode` |

### Host Execution Adapters (Load ONLY ONE)
| Active Environment | Adapter File | When to Load |
| :--- | :--- | :--- |
| Standalone CLI (`dsh`, `claude-code`, `codex`, `cursor`, `antigravity`, `gemini-cli`, `opencode`, `pi`, `omp`, `kiro`, `hermes`, `github-copilot`, `windsurf`, `cline`, `roo`, `goose`, `kimi-code`, `qwen-code`) | `adapters/standalone-cli.md` | Local Git worktrees, native subagents/swarms, clean-session cold audits, zero-pollution tooling |
| Hermes / Cross-CLI Fleet (`call-cli` v2 / `@botiverse/oar`) | `adapters/hermes-call-cli.md` | Heterogeneous multi-vendor `Arena` worktrees, `cast review`, `watch`/`steer`/`intervene`, Orca anti-nesting rules |
| Orca Multi-Bot & Worker Runtime (`orca orchestration`) | `adapters/orca-bots.md` | `Coordinator` / `Engineering Lead` / `Read-only Heterogeneous Reviewer` flows, `worker-start`, paired-host CPU fuzzing |

### Domain Taste Primitive Cards (Load ONLY ONE)
| Problem Domain | Taste Card File | Core Signal |
| :--- | :--- | :--- |
| Systems, Distributed Services & Product UI | `references/taste-primitives/software-and-ui.md` | Backpressure, idempotency, statecharts, optimistic UI, zero layout shift |
| Real-Time Games, Physics & Economy Simulation | `references/taste-primitives/game-and-simulation.md` | 28 feel, spatial, systemic, and economy balance primitives + genre clash rules |
| Diagrams, Dashboards & Information Design | `references/taste-primitives/visual-and-infographics.md` | Visual anchors, silhouette clarity, data-ink ratio, semantic contrast |
| Technical Essays, Docs & Social Distribution | `references/taste-primitives/writing-and-social.md` | First-pass self-evidence, primary anchors, upfront counter-evidence, anti-slop |
| Parametric CAD & FDM/SLA 3D Printing | `references/taste-primitives/cad-and-3d-printing.md` | Layer-line orientation, overhang geometry, tolerance gradients, snap-fit strain |
