# overlord-mode

[![CI](https://github.com/Loveacup/overlord-mode/actions/workflows/ci.yml/badge.svg)](https://github.com/Loveacup/overlord-mode/actions/workflows/ci.yml)

[English](./README.md) | [简体中文](./README.zh-CN.md)

**Tiered Adversarial Engineering & High-Compression Domain Taste Skill for AI Coding Agents**

`overlord-mode` is an open-source, MIT-licensed cross-host agent skill that replaces single-pass "looks good to me" code generation with proportional empirical rigor: tiered verification (`L1` / `L2` / `L3`), isolated parallel `Arena` worktree bakeoffs, `0-Token` deterministic seed fuzzing, permanent property-test ratchets, post-green code subtraction, and high-compression domain taste cards.

---

## Quickstart (3 Zero-Friction Paths)

Pick whichever fits your workflow — all three work out of the box with zero third-party Python dependencies (Python 3.10+ stdlib only):

| Path | How to Start | Best For |
| :--- | :--- | :--- |
| **1. One-Command Skill Install** | `npx skills@1 add Loveacup/overlord-mode` | Fast install across standard skill directories |
| **2. Conversational AI Onboarding** | Paste the 3-line prompt below into any CLI (`dsh`, Claude Code, Codex, Cursor, OpenCode, Gemini CLI, etc.) | Guided readiness check (`doctor`), domain taste selection, and `--dry-run` previewed scaffolding |
| **3. Clone + Cross-Platform Installer** | `git clone https://github.com/Loveacup/overlord-mode.git && cd overlord-mode && python3 scripts/setup.py` | Interactive or scripted multi-CLI setup across 19+ standalone CLIs (macOS, Linux, Windows) |

### Path 2 — 3-Line Conversational Onboarding Prompt
```text
Read setup/GUIDED-SETUP.md in overlord-mode and walk me through setting up this repo.
Run `python3 scripts/overlord_check.py doctor --project . --json` first (read-only),
then preview `setup.py` / `overlord_check.py init --dry-run` before making any edits.
```

### Path 3 — Direct Installer Examples (`scripts/setup.py`)
```sh
# List all 19 canonical standalone CLIs with read-only detection status
python3 scripts/setup.py --list-agents

# Install into all detected CLIs + ~/.local/bin/overlord-check wrapper (preview first)
python3 scripts/setup.py --all-detected --install-bin --dry-run
python3 scripts/setup.py --all-detected --install-bin --yes

# Target specific CLIs or an arbitrary custom harness directory
python3 scripts/setup.py --agents dsh,claude-code,codex --scope project --project /path/to/repo --yes
python3 scripts/setup.py --target-dir /path/to/custom/skills --mode copy --yes
```

---

## Supported Standalone CLIs (19+ Including `dsh`)

`scripts/cli_registry.py` is the shared single source of truth for both `scripts/setup.py` and `scripts/overlord_check.py doctor`. Probing is strictly read-only and automatically protects `~/.omp/**` and DSH `.system/**` subtrees.

| Canonical ID | CLI / Harness | Global Skills Directory (Env Override) | Project Directory |
| :--- | :--- | :--- | :--- |
| `dsh` | DeepSeek Harness | `$DSH_HOME/skills` or `~/.dsh/skills` *(never touches `.system`)* | `.dsh/skills` |
| `claude-code` | Claude Code | `$CLAUDE_CONFIG_DIR/skills` or `~/.claude/skills` | `.claude/skills` |
| `codex` | Codex CLI | `$CODEX_HOME/skills` or `~/.codex/skills` | `.agents/skills` |
| `cursor` | Cursor | `~/.cursor/skills` | `.agents/skills` |
| `antigravity` | Antigravity (`agy`) | `~/.gemini` -> `config/skills` | `.agents/skills` |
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
| `universal` | Standard `.agents/skills` | `~/.agents/skills` | `.agents/skills` |
| *Custom* | Any other harness | `--target-dir <dir>` -> `<dir>/overlord-mode` | `--target-dir <dir>` |

---

## Intensity Tiers (`L1` / `L2` / `L3`) & Six Core Adversarial Loops

| Tier | Name | When to Use | Required Proof |
| :--- | :--- | :--- | :--- |
| **`L1`** | **Default / Lean** | Routine features, small bug fixes, low blast radius | Single-path build + real process boot, live input execution, and read-back verification. Zero extra ceremony or speculative abstractions. |
| **`L2`** | **Adversarial Ratchet** | Stateful logic, parsers, concurrency, protocols, regressions | Explicit invariant extraction + permanent property-test ratchet + `0-Token` deterministic seed fuzzing + cold red-team ("disgusting rat") audit + post-green subtraction. |
| **`L3`** | **Full Overlord** | Ambiguous `0->1` architecture, high-stakes core systems | Multi-worktree parallel `Arena` bakeoff (heterogeneous judging, manual mechanism grafting, branch pruning) + formal/bounded invariant checking (`TLA+` / `Lean` / exhaustive state proof) + large-scale seed sweeps + `hyperfine` profiling + aggressive subtraction. |

1. **Parallel `Arena` Bakeoff & Graft**: Run `2–4` independent candidates in isolated Git worktrees from a neutral 4-Part Brief, score against an explicit rubric, graft winning mechanisms manually, and prune losing branches.
2. **`0-Token` Headless Deterministic Fuzzing & Replay Seeds**: Drive target commands across seed ranges (`OVERLORD_SEED` / `{seed}`), record crashes and bounded process-group timeouts into a JSON replay manifest, and iterate via `--replay` until zero failures remain.
3. **Degenerate Strategy & Griefing Red-Team Audit**: Audit from a fresh, zero-history context (ideally a different model family) hunting softlocks, duplication exploits, `limit ± 1` boundary cliffs, and untouched-caller collateral breakage.
4. **Implicit Invariant Extraction & Formal Verification**: Turn unstated conservation, monotonicity, idempotency, and liveness assumptions into runtime assertions (`L2`) or formal `TLA+` / `Lean` / bounded model proofs (`L3`).
5. **Property-Test Ratchet**: Convert every non-trivial defect into a generative property test (`hypothesis`, `fast-check`, `proptest`, `quickcheck`, `rapid`) enforced by `overlord_check.py ratchet`.
6. **Empirical Boot & Drive + Post-Green Subtraction**: Prove behavior against the real running system, snapshot baseline LOC and benchmark latency, delete dead wrappers/shims, and enforce non-regression via `overlord_check.py subtract`.

---

## 10-Second Smoke Demo (`examples/quickstart-demo/`)

Run the full deterministic verification loop (`fuzz` -> `--replay` -> `ratchet` -> `snapshot` / `subtract`) right now with zero third-party packages:

```sh
# 1. Catch seeded self-transfer balance duplication (exits 1)
python3 scripts/overlord_check.py fuzz --seeds 20 --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --buggy --seed {seed}

# 2. Replay failing seeds against the fixed ledger (exits 0, moves seeds to resolved_seeds)
python3 scripts/overlord_check.py fuzz --replay overlord-artifacts/demo-fuzz.json \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# 3. Verify ratchet cleanliness and authentic @given property-test marker (exits 0)
python3 scripts/overlord_check.py ratchet --manifest overlord-artifacts/demo-fuzz.json \
  --root examples/quickstart-demo --tests-glob 'test_*.py' --min-property-tests 1 \
  --verify-cmd python3 examples/quickstart-demo/sim_driver.py --seed {seed}
```

See [`examples/quickstart-demo/README.md`](./examples/quickstart-demo/README.md) for the complete walkthrough including `snapshot` and `subtract`.

---

## Deterministic Verification CLI (`scripts/overlord_check.py`)

Pure Python 3.10+ stdlib (`shell=False`, cross-platform process-group timeout teardown on POSIX and Windows, atomic file writes, fail-closed `exit 2` on invalid inputs):

### 1. `doctor` — Read-Only Environment & CLI Readiness Probe
```sh
python3 scripts/overlord_check.py doctor --project .
python3 scripts/overlord_check.py doctor --project . --json
```
Checks `L1` (`python3 >= 3.10`, `git`), `L2` (`uv`, `pytest`, `hypothesis`, `node`, `npm`, `cargo`, `tokei`, `hyperfine`), `L3` (`tlc`/`java`, `lean`, `call-cli`, `orca`), scans all 19 standalone CLIs read-only, and prints OS-specific install hints without executing package managers.

### 2. `init` — Safe Idempotent Project Scaffolding
```sh
# Preview first (zero writes)
python3 scripts/overlord_check.py init --root . --tier L2 --domain software-and-ui --with-ci --inject-agent-doc AGENTS.md --dry-run

# Apply .overlord.json, .gitignore (overlord-artifacts/), optional CI workflow, and anchored agent doc block
python3 scripts/overlord_check.py init --root . --tier L2 --domain software-and-ui --with-ci --inject-agent-doc AGENTS.md

# Cleanly remove the anchored agent doc block without touching surrounding prose
python3 scripts/overlord_check.py init --root . --remove-agent-doc AGENTS.md
```

### 3. `fuzz`, `ratchet`, `snapshot`, and `subtract`
```sh
./scripts/overlord_check.py fuzz --seeds 100 --jobs 8 --timeout 5.0 --manifest overlord-artifacts/fuzz.json -- python3 tests/sim_driver.py --seed {seed}
./scripts/overlord_check.py fuzz --replay overlord-artifacts/fuzz.json --manifest overlord-artifacts/fuzz.json -- python3 tests/sim_driver.py --seed {seed}
./scripts/overlord_check.py ratchet --manifest overlord-artifacts/fuzz.json --root . --tests-glob 'tests/**/test_*.py' --min-property-tests 2 -- python3 -m unittest discover -s tests
./scripts/overlord_check.py snapshot --root . --out overlord-artifacts/before.json --runs 5 -- python3 -m unittest discover -s tests
./scripts/overlord_check.py subtract --before overlord-artifacts/before.json --after overlord-artifacts/after.json --max-regression-pct 5.0 -- python3 -m unittest discover -s tests
```

### Progressive Disclosure Adapters & Domain Taste Cards
- **Onboarding Playbook**: [`setup/GUIDED-SETUP.md`](./setup/GUIDED-SETUP.md)
- **Host Adapters (load ONLY ONE)**: [`adapters/standalone-cli.md`](./adapters/standalone-cli.md) | [`adapters/hermes-call-cli.md`](./adapters/hermes-call-cli.md) | [`adapters/orca-bots.md`](./adapters/orca-bots.md)
- **Domain Taste Cards (load ONLY ONE)**: [`software-and-ui.md`](./references/taste-primitives/software-and-ui.md) | [`game-and-simulation.md`](./references/taste-primitives/game-and-simulation.md) *(28 primitives)* | [`visual-and-infographics.md`](./references/taste-primitives/visual-and-infographics.md) | [`writing-and-social.md`](./references/taste-primitives/writing-and-social.md) | [`cad-and-3d-printing.md`](./references/taste-primitives/cad-and-3d-printing.md)

### Running the Self-Test Suite
```sh
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s examples/quickstart-demo -v
```

---

## Repository Layout

```text
overlord-mode/
├── .github/
│   └── workflows/
│       └── ci.yml                                  # Cross-platform CI (Linux/macOS/Windows x Py 3.10/3.12)
├── LICENSE                                         # MIT License
├── README.md                                       # English documentation
├── README.zh-CN.md                                 # Simplified Chinese documentation
├── SKILL.md                                        # Core tiered skill & on-demand routing contract
├── adapters/
│   ├── standalone-cli.md                           # 19+ standalone CLIs (incl. dsh) & Git worktree guide
│   ├── hermes-call-cli.md                          # Cross-CLI multi-vendor call-cli v2 guide
│   └── orca-bots.md                                # Orca multi-role & paired-host guide
├── examples/
│   └── quickstart-demo/
│       ├── README.md                               # 10-second smoke walkthrough
│       ├── ledger.py                               # Balance-conservation ledger with --buggy mode
│       ├── sim_driver.py                           # Deterministic 0-Token fuzz driver
│       └── test_ledger.py                          # unittest + @given property-test suite
├── references/
│   └── taste-primitives/
│       ├── software-and-ui.md                      # Distributed systems & UI taste card
│       ├── game-and-simulation.md                  # 28 game & simulation primitives
│       ├── visual-and-infographics.md              # Diagrams & quantitative visual design
│       ├── writing-and-social.md                   # Technical prose & argument structure
│       └── cad-and-3d-printing.md                  # Parametric CAD & additive manufacturing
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

---

## Acknowledgments

Inspired by Lauren Tan (`@potetotes`) and her open-source work on adversarial engineering workflows and high-compression domain-jargon prompting. All prose, adapters, taste cards, and verification tooling in `overlord-mode` are independently authored from scratch.

---

## License

Released under the [MIT License](./LICENSE). Copyright (c) 2026 Alex Cai.
