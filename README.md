<div align="center">

<img src="./assets/banner.svg" alt="overlord-mode: proportional L1, L2, and L3 adversarial engineering with deterministic seed verification for AI coding agents" width="1200" />

# overlord-mode

**Scale AI coding rigor across L1, L2, and L3 with 0-Token deterministic fuzzing, property-test ratchets, cold red-team audits, and post-green code subtraction.**

[![CI](https://github.com/Loveacup/overlord-mode/actions/workflows/ci.yml/badge.svg)](https://github.com/Loveacup/overlord-mode/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg)](./LICENSE)

English · [简体中文](./README.zh-CN.md)

[Why overlord-mode](#why-overlord-mode) · [Quick start](#first-success) · [How it works](#how-it-works) · [Setup & reference](#deep-dives)

</div>

---

<a id="why-overlord-mode"></a>
## Why overlord-mode

`overlord-mode` is an MIT-licensed cross-host agent skill (a portable workflow and verification package loaded by AI coding CLIs) backed by a pure Python `3.10+` standard-library CLI (`scripts/overlord_check.py`). It helps engineers and coding agents match verification depth to task risk across three tiers (`L1`, `L2`, `L3`) so agents stop calling a feature finished after a handful of happy-path checks.

**Scope boundary:** It stays out of model-provider wrappers, avoids spending LLM tokens to simulate load, and keeps small routine edits on a lean single-pass path (`L1`) with zero extra ceremony.

### A concrete bug it catches (`examples/quickstart-demo/`)

Consider an everyday agent failure reproduced directly in [`examples/quickstart-demo/`](./examples/quickstart-demo/). An agent writes an integer balance-transfer ledger (`ledger.py`, 8 accounts starting at `100` each, total supply `800`) enforcing two invariants: every balance stays `>= 0` and total supply stays at `800`. Standard transfers between distinct accounts pass unit tests, so a rushed agent stops there and misses a self-transfer (`src == dst`) defect where reading both balances before writing lets the credit overwrite the debit.

Running the deterministic verification loop closes the gap in seconds with zero third-party packages:

1. **Catch (`fuzz`)**: A `0-Token` deterministic seed sweep (a local script driven by integer seeds instead of LLM calls) runs 20 seeds against `--buggy`, fails immediately (`exit 1`, `total=20 passed=6 failed=14`), and writes all 14 failing seeds (`0, 1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14, 15, 18`) into a JSON replay manifest. On seed `0`, step `1`, stderr pins down the violation:
   `INVARIANT VIOLATION seed=0 step=1 transfer=(grace->grace, 3): total supply mismatch: actual=803 expected=800`.
2. **Prove fixed (`--replay`)**: Switching to the fixed ledger and replaying only those 14 saved failing seeds turns green (`exit 0`, `total=14 passed=14 failed=0`) and moves every seed into `resolved_seeds`.
3. **Lock permanently (`ratchet`)**: A property-test ratchet (generative tests that throw randomized operation sequences at the invariant) confirms zero unresolved failure seeds remain and checks that authentic `@given` property tests exist in `examples/quickstart-demo/test_ledger.py`.
4. **Trim without regression (`snapshot` + `subtract`)**: After tests pass, `snapshot` records code lines (`files=3 code_lines=212`) and median test latency, and `subtract` verifies that deleting dead code or unnecessary wrappers keeps code size flat or smaller, tests passing, and runtime within budget.

Observed CLI receipts from running [`examples/quickstart-demo/`](./examples/quickstart-demo/):

```text
[FAIL] overlord fuzz (fuzz): total=20 passed=6 failed=14
  # seed 0 stderr: INVARIANT VIOLATION seed=0 step=1 transfer=(grace->grace, 3): total supply mismatch: actual=803 expected=800
[PASS] overlord fuzz (replay): total=14 passed=14 failed=0
[PASS] overlord ratchet: seeds_passed=True property_markers=1/1
[PASS] overlord subtract: code_lines 212 -> 212 (delta=0, reduction=0.0%)
```

---

<a id="first-success"></a>
## Quick start

**Prerequisites:** Python `3.10+` (standard library only, zero pip packages required) and `git`.

### Option 1: Try the 10-second verification demo first

Run the local verification cycle in a fresh clone without installing anything globally. Artifacts write only to `overlord-artifacts/` (already in `.gitignore`):

```sh
git clone https://github.com/Loveacup/overlord-mode.git
cd overlord-mode

# 1. Catch seeded self-transfer balance duplication (expected exit 1, 14/20 seeds fail)
python3 scripts/overlord_check.py fuzz \
  --seeds 20 \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --buggy --seed {seed}

# 2. Replay only the failed seeds against the fixed ledger (expected exit 0, 14/14 pass)
python3 scripts/overlord_check.py fuzz \
  --replay overlord-artifacts/demo-fuzz.json \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# 3. Verify zero unresolved seeds and authentic @given property-test coverage (expected exit 0)
python3 scripts/overlord_check.py ratchet \
  --manifest overlord-artifacts/demo-fuzz.json \
  --root examples/quickstart-demo \
  --tests-glob 'test_*.py' \
  --min-property-tests 1 \
  --verify-cmd python3 examples/quickstart-demo/sim_driver.py --seed {seed}
```

See [`examples/quickstart-demo/README.md`](./examples/quickstart-demo/README.md) for the remaining `unittest`, `snapshot`, and `subtract` steps.

### Option 2: Install into your coding CLIs or project

Choose either the standard `skills` CLI (requires Node.js / `npx`) or the zero-dependency Python installer supporting 19+ standalone CLIs (including DeepSeek Harness `dsh`):

```sh
# A. Standard skills CLI (inspect read-only first, then install)
npx skills add Loveacup/overlord-mode --list
npx skills add Loveacup/overlord-mode
```

```sh
# B. Zero-Node cross-platform installer (from the cloned overlord-mode directory)
python3 scripts/setup.py --list-agents
python3 scripts/setup.py --all-detected --install-bin --dry-run
python3 scripts/setup.py --all-detected --install-bin --yes
```

Running `python3 scripts/setup.py` without flags starts an interactive terminal wizard. Once installed, run `overlord-check doctor --project .` inside any target repository (read-only) or expand the [AI-guided onboarding prompt](#deep-dives) below to let your coding agent inspect the repo and preview `--dry-run` scaffolding before writing files.

---

<a id="how-it-works"></a>
## How it works

<p align="center">
  <img src="./assets/architecture.svg" alt="Control-flow diagram of overlord-mode: Risk Triage branches into L1 Lean (Direct Empirical Boot and Drive to PASS), L2 Ratchet (0-Token Seed Fuzz with FAIL-to-Fix replay loop, Property Ratchet, Cold Red-Team, Subtract to PASS), and L3 Overlord (Parallel Arena Worktrees, Heterogeneous Judge and Graft, Formal Invariants in TLA+ or Lean, then L2 Gates)" width="1100" />
</p>

*Conceptual control-flow diagram: Risk Triage routes each task straight to the lowest fitting tier (`L1`, `L2`, or `L3`) rather than forcing routine edits through parallel worktrees or formal proofs.*

### Intensity tiers (`L1` / `L2` / `L3`)

**At every tier**, keep caller interfaces stable. Each module defines defaults for its models, other dependencies, environment and policies. Expose only the parameters that vary, without adding a configuration layer.

- **Decision calls**, including lightweight classification, default to a model group with dynamic membership. Never pin members or call them directly and automatically. Use explicit adapters only where standalone deployments require them. Preserve response provenance, per-field probabilities, safety thresholds, timeout handling and tenant isolation. If access is denied or the service is manually disabled, stop immediately and report it.
- **Other LLM calls** inherit the main agent’s model unless the user selects another. Keep overrides local to the module. Fall back to the main agent only when available and permitted. Without a host, require an explicit model.

| Tier | Mode | When to use | Mandatory proof |
| :--- | :--- | :--- | :--- |
| **`L1`** | **Default / Lean** | Routine features, small bug fixes, low blast radius | Single-path implementation; real process boot, live input execution, and output read-back. Zero extra ceremony or speculative wrappers. |
| **`L2`** | **Adversarial Ratchet** | Stateful logic, parsers, concurrency, protocols, regressions | Explicit invariant extraction + permanent property-test ratchet + `0-Token` deterministic seed fuzzing + cold red-team audit + post-green code subtraction. |
| **`L3`** | **Full Overlord** | Ambiguous `0->1` designs, high-stakes core systems | Parallel `Arena` worktrees (2–4 isolated lanes, heterogeneous judging, manual grafting, branch pruning) + formal/bounded invariant checking (`TLA+` / `Lean` / exhaustive state proof) + large-scale seed sweeps + `hyperfine` profiling + `L2` gates. |

### Six core adversarial loops

| Loop | Failure mode it prevents | Verifiable artifact |
| :--- | :--- | :--- |
| **1. Parallel `Arena` Bakeoff & Graft** (isolated Git worktrees from a neutral 4-Part Brief) | Sunk-cost patching on a weak first draft during ambiguous `0->1` architecture work | Scored rubric across 2–4 candidates, champion branch with manually grafted mechanisms, pruned losing worktrees |
| **2. `0-Token` Deterministic Fuzzing & Replay** (local seed sweeps via `OVERLORD_SEED` / `{seed}`) | Rare state/order bugs slipping past static tests, or burning LLM tokens on synthetic load | Versioned JSON replay manifest (`failures` moved to `resolved_seeds`) + `exit 0` `--replay` receipt |
| **3. Cold Red-Team Audit ("Disgusting Rat")** (zero-history review, ideally a different model family) | Softlocks, state duplication exploits, `limit ± 1` boundary cliffs, and silent breaks on untouched callers | Reproducible attack-surface findings and verified untouched-caller trace |
| **4. Implicit Invariant Extraction & Formal Proof** (surfacing conservation, monotonicity, idempotency, liveness) | Hidden system assumptions drifting silently across edits | Runtime/fuzz assertions (`L2`) or `TLA+` / `Lean` / bounded model proof or minimal counterexample (`L3`) |
| **5. Property-Test Ratchet** (generative tests: `hypothesis`, `fast-check`, `proptest`, `quickcheck`, `rapid`) | Closing a bug class with one fragile point example that later edits regress | Passing `overlord_check.py ratchet` receipt confirming zero unresolved seeds and authentic property-test markers |
| **6. Empirical Boot & Drive + Post-Green Subtraction** (live run, baseline snapshot, then deleting bloat) | Shipping "compiles on paper" code or accumulating dead wrappers and shims after fixes | Live execution read-back + `snapshot` JSONs + passing `overlord_check.py subtract` receipt (`LOC <=` baseline, tests green, latency within budget) |

To keep agent context windows focused, `SKILL.md` loads **at most one** host adapter and **at most one** domain taste card (a compact domain checklist with explicit mechanism clash warnings) per task.

---

<a id="deep-dives"></a>
## Setup guides & reference

Operational references, the AI setup prompt, CLI flags, and the repository map live inside the collapsed panels below.

<details>
<summary>AI-guided onboarding prompt (paste into any coding CLI)</summary>

Copy this prompt into your coding CLI (`dsh`, Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Hermes, Antigravity, etc.) inside the project you want to configure. It discovers where `overlord-mode` is installed on your machine first instead of assuming relative `scripts/` paths exist in your repo:

```text
Help me configure overlord-mode for this repository.

1. Discover the installed overlord-mode directory or `overlord-check` on $PATH first (check active project/global skill roots such as `.dsh/skills/overlord-mode`, `.claude/skills/overlord-mode`, `.agents/skills/overlord-mode`, `~/.dsh/skills/overlord-mode`, `~/.claude/skills/overlord-mode`, `~/.codex/skills/overlord-mode`, `~/.agents/skills/overlord-mode`, or my local clone). Never assume `./scripts/overlord_check.py` exists in this repo.
2. Read `<overlord-mode-dir>/setup/GUIDED-SETUP.md`, then run a strictly read-only environment probe against this repo (`overlord-check doctor --project . --json` or `python3 <overlord-mode-dir>/scripts/overlord_check.py doctor --project . --json`). Do not install system packages or modify `~/.omp/**` or `.system/**`.
3. Summarize L1/L2/L3 tool readiness and detected CLIs briefly, then ask me 2-3 short questions in one turn: single domain taste card, default tier (L1 or L2), and install scope plus optional `.overlord.json` / CI / `AGENTS.md` scaffolding.
4. Preview every planned file write with `--dry-run` (`setup.py ... --dry-run` and `overlord_check.py init ... --dry-run`) and wait for my explicit approval before modifying any file.
5. After I approve and changes apply, run the 10-second smoke verification loop from `<overlord-mode-dir>/examples/quickstart-demo/` using a temporary manifest directory (`mktemp -d`) so the skill directory stays clean, and report the actual commands, exit codes, and results.
```

Full onboarding playbook: [`setup/GUIDED-SETUP.md`](./setup/GUIDED-SETUP.md).

</details>

<details>
<summary>Supported standalone CLIs (19+ canonical IDs, including DeepSeek Harness dsh)</summary>

`scripts/cli_registry.py` is the shared source of truth for both `scripts/setup.py` and `scripts/overlord_check.py doctor`. Probing is strictly read-only, and fail-closed path guards never stat, modify, or delete `~/.omp/**` or DSH `.system/**` (`$DSH_HOME/skills/.system/**` / `~/.dsh/skills/.system/**`).

| Canonical ID | CLI / Harness | Global Skills Directory (Env Override) | Project Directory |
| :--- | :--- | :--- | :--- |
| `dsh` | DeepSeek Harness | `$DSH_HOME/skills` or `~/.dsh/skills` *(never touches `.system`)* | `.dsh/skills` *(also checks `.agents/skills`)* |
| `claude-code` | Claude Code | `$CLAUDE_CONFIG_DIR/skills` or `~/.claude/skills` | `.claude/skills` |
| `codex` | Codex CLI | `$CODEX_HOME/skills` or `~/.codex/skills` | `.agents/skills` |
| `cursor` | Cursor | `~/.cursor/skills` | `.agents/skills` *(also checks `.cursor/skills`)* |
| `antigravity` | Antigravity (`agy`) | `~/.gemini/config/skills` | `.agents/skills` |
| `gemini-cli` | Gemini CLI | `~/.gemini/skills` | `.agents/skills` |
| `opencode` | OpenCode | `$XDG_CONFIG_HOME/opencode/skills` or `~/.config/opencode/skills` | `.agents/skills` |
| `pi` | Pi | `~/.pi/agent/skills` | `.agents/skills` |
| `omp` | Oh My Pi | `~/.agents/pools/omp` (else `~/.agents/skills`; *never touches `~/.omp`*) | `.agents/skills` |
| `kiro` | Kiro CLI | `~/.kiro/skills` | `.kiro/skills` |
| `hermes` | Hermes Agent | `$HERMES_HOME/skills` or `~/.hermes/skills` | `.hermes/skills` |
| `github-copilot` | GitHub Copilot | `~/.copilot/skills` | `.agents/skills` |
| `windsurf` | Windsurf | `~/.codeium/windsurf/skills` | `.windsurf/skills` |
| `cline` | Cline | `~/.agents/skills` | `.agents/skills` |
| `roo` | Roo Code | `~/.roo/skills` | `.roo/skills` |
| `goose` | Goose | `$XDG_CONFIG_HOME/goose/skills` or `~/.config/goose/skills` | `.agents/skills` |
| `kimi-code` | Kimi Code CLI | `~/.agents/skills` | `.agents/skills` |
| `qwen-code` | Qwen Code | `~/.qwen/skills` | `.qwen/skills` |
| `universal` | Universal (`.agents/skills`) | `~/.agents/skills` | `.agents/skills` |
| *Custom* | Any other harness | `--target-dir <dir>` -> `<dir>/overlord-mode` | `--target-dir <dir>` |

</details>

<details>
<summary>Complete CLI reference (scripts/overlord_check.py &amp; scripts/setup.py)</summary>

Both scripts run on pure Python `3.10+` stdlib (`shell=False`, cross-platform POSIX/Windows process-group timeout teardown, atomic writes, exit `0` pass, exit `1` gate failure, exit `2` fail-closed validation or protected-path error).

**1. `doctor` — read-only environment & 19-CLI readiness probe**

```sh
python3 scripts/overlord_check.py doctor --project .
python3 scripts/overlord_check.py doctor --project . --json
```

Probes `L1` (`python3 >= 3.10`, `git`), `L2` (`uv`, `pytest`, `hypothesis`, `node`, `npm`, `cargo`, `tokei`, `hyperfine`), and `L3` (`tlc`/`java`, `lean`, `call-cli`, `orca`), scans all 19 canonical CLIs read-only, and prints OS-specific install hints without invoking package managers.

**2. `init` — safe idempotent project scaffolding**

```sh
# Preview planned writes (zero filesystem changes)
python3 scripts/overlord_check.py init --root . --tier L2 --domain software-and-ui \
  --with-ci --inject-agent-doc AGENTS.md --dry-run

# Create/update .overlord.json, .gitignore (overlord-artifacts/), CI workflow, and anchored agent doc block
python3 scripts/overlord_check.py init --root . --tier L2 --domain software-and-ui \
  --with-ci --inject-agent-doc AGENTS.md

# Strip only the anchored overlord-mode block without touching surrounding prose
python3 scripts/overlord_check.py init --root . --remove-agent-doc AGENTS.md
```

**3. `fuzz`, `ratchet`, `snapshot`, and `subtract` — deterministic gatekeepers**

```sh
# 0-Token deterministic seed sweep (supports --seeds N, --start-seed S --count N, --jobs, --timeout, --json)
python3 scripts/overlord_check.py fuzz --seeds 20 --jobs 4 --timeout 5.0 \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --buggy --seed {seed}

# Replay only failed seeds from an existing manifest
python3 scripts/overlord_check.py fuzz --replay overlord-artifacts/demo-fuzz.json \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# Enforce zero unresolved seeds + authentic property-test markers (@given, fc.assert(, proptest!, quickcheck!, rapid.Check(, Prop.forAll()
python3 scripts/overlord_check.py ratchet --manifest overlord-artifacts/demo-fuzz.json \
  --root examples/quickstart-demo --tests-glob 'test_*.py' --min-property-tests 1 \
  --verify-cmd python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# Capture before/after LOC + median benchmark latency snapshots (omit --no-tokei to auto-use tokei if installed)
python3 scripts/overlord_check.py snapshot --root examples/quickstart-demo \
  --out overlord-artifacts/demo-before.json --no-tokei --runs 3 \
  -- python3 -m unittest discover -s examples/quickstart-demo
python3 scripts/overlord_check.py snapshot --root examples/quickstart-demo \
  --out overlord-artifacts/demo-after.json --no-tokei --runs 3 \
  -- python3 -m unittest discover -s examples/quickstart-demo

# Gate post-green subtraction (--min-reduction-pct optional; --max-regression-pct defaults to 5.0)
python3 scripts/overlord_check.py subtract --before overlord-artifacts/demo-before.json \
  --after overlord-artifacts/demo-after.json --max-regression-pct 25.0 \
  -- python3 -m unittest discover -s examples/quickstart-demo
```

**4. `scripts/setup.py` — cross-platform installer & uninstaller**

```sh
# Read-only listing of all 19 canonical standalone CLIs
python3 scripts/setup.py --list-agents

# Preview or install globally into all detected CLIs + ~/.local/bin/overlord-check wrapper
python3 scripts/setup.py --all-detected --install-bin --dry-run
python3 scripts/setup.py --all-detected --install-bin --yes

# Scope to specific CLIs in a project repo or an arbitrary custom directory (preview with --dry-run first)
python3 scripts/setup.py --agents dsh,claude-code,codex --scope project --project /path/to/repo --dry-run
python3 scripts/setup.py --target-dir /path/to/custom/skills --mode copy --dry-run

# Uninstall managed installs (and bin wrapper when --install-bin is passed)
python3 scripts/setup.py --all-detected --install-bin --uninstall --dry-run
```

**5. Self-test suites**

```sh
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s examples/quickstart-demo -v
```

</details>

<details>
<summary>Domain taste cards (5 cards), host adapters &amp; repository layout</summary>

**Core Skill & Onboarding**
- [`SKILL.md`](./SKILL.md) — Tiered execution contract (`L1` / `L2` / `L3`), 4-Part Brief protocol, and progressive disclosure routing
- [`setup/GUIDED-SETUP.md`](./setup/GUIDED-SETUP.md) — 4-step conversational onboarding playbook

**Host Execution Adapters (load at most one per task)**
- [`adapters/standalone-cli.md`](./adapters/standalone-cli.md) — Native Git worktrees, subagents/swarms, and clean-session cold audits across 19+ standalone CLIs (including `dsh`)
- [`adapters/hermes-call-cli.md`](./adapters/hermes-call-cli.md) — Cross-CLI heterogeneous multi-vendor orchestration via `call-cli` v2 (`@botiverse/oar`)
- [`adapters/orca-bots.md`](./adapters/orca-bots.md) — Multi-role `Coordinator` / `Engineering Lead` / `Read-only Heterogeneous Reviewer` flows and paired-host CPU fuzzing

**Domain Taste Primitive Cards (load at most one per task)**
- [`references/taste-primitives/software-and-ui.md`](./references/taste-primitives/software-and-ui.md) *(13 primitives)* — Distributed systems, APIs, CLIs, and product UI
- [`references/taste-primitives/game-and-simulation.md`](./references/taste-primitives/game-and-simulation.md) *(28 primitives)* — Real-time games, physics, spatial architecture, and economy balance with genre clash warnings
- [`references/taste-primitives/visual-and-infographics.md`](./references/taste-primitives/visual-and-infographics.md) *(12 primitives)* — Diagrams, dashboards, and quantitative visual design
- [`references/taste-primitives/writing-and-social.md`](./references/taste-primitives/writing-and-social.md) *(10 primitives)* — Technical RFCs, essays, documentation, and social distribution
- [`references/taste-primitives/cad-and-3d-printing.md`](./references/taste-primitives/cad-and-3d-printing.md) *(12 primitives)* — Parametric CAD and FDM/SLA additive manufacturing

**Repository Layout**

```text
overlord-mode/
├── .github/
│   └── workflows/
│       └── ci.yml                                  # Cross-platform CI (Linux/macOS/Windows x Py 3.10/3.12)
├── .gitignore                                      # Ignores __pycache__, overlord-artifacts/, .agents/
├── LICENSE                                         # MIT License
├── README.md                                       # English documentation
├── README.zh-CN.md                                 # Simplified Chinese documentation
├── SKILL.md                                        # Core tiered skill & on-demand routing contract
├── adapters/
│   ├── hermes-call-cli.md                          # Cross-CLI multi-vendor call-cli v2 guide
│   ├── orca-bots.md                                # Orca multi-role & paired-host guide
│   └── standalone-cli.md                           # 19+ standalone CLIs (incl. dsh) & Git worktree guide
├── assets/
│   ├── architecture.svg                            # L1 / L2 / L3 control-flow architecture diagram
│   └── banner.svg                                  # Hero banner (1200x340, light/dark GitHub resilient)
├── examples/
│   └── quickstart-demo/
│       ├── README.md                               # 10-second smoke walkthrough
│       ├── ledger.py                               # Balance-conservation ledger with --buggy mode
│       ├── sim_driver.py                           # Deterministic 0-Token fuzz driver
│       └── test_ledger.py                          # unittest + @given property-test suite
├── references/
│   └── taste-primitives/
│       ├── cad-and-3d-printing.md                  # 12 parametric CAD & 3D printing primitives
│       ├── game-and-simulation.md                  # 28 game & simulation primitives
│       ├── software-and-ui.md                      # 13 distributed systems & UI primitives
│       ├── visual-and-infographics.md              # 12 diagram & quantitative visual primitives
│       └── writing-and-social.md                   # 10 technical prose & argument primitives
├── scripts/
│   ├── cli_registry.py                             # Shared 19-CLI registry & protected-path guard
│   ├── overlord_check.py                           # Verification CLI (fuzz/snapshot/subtract/ratchet/doctor/init)
│   └── setup.py                                    # Cross-platform automated installer/uninstaller
├── setup/
│   └── GUIDED-SETUP.md                             # 4-step conversational onboarding playbook
└── tests/
    ├── __init__.py                                 # Test package marker
    ├── test_overlord_check.py                      # Verification CLI, doctor, init & demo tests
    └── test_setup.py                               # Automated setup & CLI registry security/behavior tests
```

</details>

---

<a id="acknowledgments"></a>
## Acknowledgments

Inspired by Lauren Tan (`@poteto`) and her open-source work on adversarial engineering workflows and high-compression domain-jargon prompting. All prose, visuals, adapters, taste cards, and verification tooling in `overlord-mode` are independently authored from scratch.

<a id="license"></a>
## License

Released under the [MIT License](./LICENSE). Copyright (c) 2026 Alex Cai.
