# Guided Conversational Setup (`setup/GUIDED-SETUP.md`)

Load this playbook when a user asks to set up, install, configure, or check readiness for `overlord-mode` in any standalone CLI (`dsh`, Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Kiro, Pi, Oh My Pi, Hermes, Antigravity, GitHub Copilot, Windsurf, Cline, Roo Code, Goose, Kimi Code, Qwen Code, or custom `--target-dir`).

Follow the four steps below in order. Never auto-install system packages, never silently replace existing user files, and always preview writes with `--dry-run` before asking to apply.

---

## Step 1 — Read-Only Environment Probe

Run the read-only readiness probe first (it creates zero files or directories and never touches `~/.omp/**` or DSH `.system/**`):

```sh
python3 scripts/overlord_check.py doctor --project . --json
```

Translate the JSON report into a brief, plain-language summary for the user:
- **`L1` Required (`python3 >= 3.10`, `git`)**: Must be green before continuing. If either is missing, print the OS-specific `install_hints` from the report and pause until the user installs it.
- **`L2` Recommended (`uv`, `pytest`, `hypothesis`, `node`, `npm`, `cargo`, `tokei`, `hyperfine`)**: Summarize which are already present and which optional ones unlock property tests or fast LOC/benchmark gates. Never install them automatically.
- **`L3` Optional (`tlc`/`java`, `lean`, `call-cli`, `orca`)**: Mention only if the user plans to run formal verification or cross-CLI multi-agent bakeoffs.
- **Detected CLIs**: List the detected standalone CLIs and whether `overlord-mode` is already installed globally or in the current project.

---

## Step 2 — Lightweight Project Calibration (2–3 Questions Only)

Ask at most three short questions in one turn:

1. **Domain Taste Card**: Which single domain best fits this project?
   - `software-and-ui` (distributed systems, APIs, CLIs, product UI)
   - `game-and-simulation` (real-time games, physics, economy loops — 28 primitives)
   - `visual-and-infographics` (diagrams, dashboards, information design)
   - `writing-and-social` (technical RFCs, essays, distribution)
   - `cad-and-3d-printing` (parametric CAD, FDM/SLA tolerances)
   - *Note*: Briefly call out the top 1–2 genre/trade-off conflict warnings from the selected card once the user picks one.
2. **Default Intensity Tier**: Start with `L1` (lean single-path + live empirical proof for routine features) or `L2` (adversarial ratchet with invariants, deterministic fuzzing, cold red-team, and subtraction for stateful/high-risk systems)? *(Keep `L3` per-task rather than as a permanent default.)*
3. **Install Scope & Optional Scaffolding**:
   - Install `overlord-mode` globally across detected CLIs, scoped to this project, or into a custom `--target-dir`?
   - Also scaffold `.overlord.json` + `.gitignore` entry, optional `.github/workflows/overlord-ratchet.yml` (`--with-ci`), and an anchored block in `AGENTS.md` or `CLAUDE.md` (`--inject-agent-doc`)?
   - Working solo in a single standalone CLI (`adapters/standalone-cli.md`) or orchestrating heterogeneous CLIs (`adapters/hermes-call-cli.md` / `adapters/orca-bots.md`)?

---

## Step 3 — Dry-Run Preview, Confirmation & Apply

Always run dry-run previews first so the user sees every exact destination path before a single byte is written:

```sh
# Preview skill installation (zero writes)
python3 scripts/setup.py --all-detected --scope global --dry-run

# Preview project scaffolding (zero writes)
python3 scripts/overlord_check.py init \
  --root . \
  --tier L2 \
  --domain software-and-ui \
  --with-ci \
  --inject-agent-doc AGENTS.md \
  --dry-run
```

Show the planned actions (`create`, `update`, `unchanged`, target paths, install mode) and **wait for explicit user confirmation**. Once approved, run the exact commands without `--dry-run` (pass `--yes` to `setup.py` for non-interactive confirmation; never pass `--force` unless the user explicitly asks to replace an unmanaged existing file or directory).

---

## Step 4 — 10-Second Smoke Loop & Tailored Starter Prompts

Verify the deterministic gate pipeline live on the built-in zero-dependency demo:

```sh
# 1. Catch seeded invariant bugs with 0-Token fuzzing (expected exit 1)
python3 scripts/overlord_check.py fuzz --seeds 20 --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --buggy --seed {seed}

# 2. Replay failing seeds against the fixed implementation (expected exit 0)
python3 scripts/overlord_check.py fuzz --replay overlord-artifacts/demo-fuzz.json \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# 3. Verify property-test ratchet and unit suite (expected exit 0)
python3 scripts/overlord_check.py ratchet --manifest overlord-artifacts/demo-fuzz.json \
  --root examples/quickstart-demo --tests-glob 'test_*.py' --min-property-tests 1 \
  -- python3 examples/quickstart-demo/sim_driver.py --seed {seed}
python3 -m unittest discover -s examples/quickstart-demo -v
```

Close onboarding by giving the user three ready-to-paste starter prompts tailored to their chosen domain and tier:

1. **`L1` Lean Delivery**: *"Use `overlord-mode` at tier `L1` with `references/taste-primitives/<domain>.md`. Implement `<small task>`, boot the real process, verify live outputs, and avoid unnecessary abstractions."*
2. **`L2` Adversarial Ratchet**: *"Use `overlord-mode` at tier `L2` with `<domain>`. Extract invariants for `<stateful component>`, write a `0-Token` seed fuzz driver, lock every failing class into a property test, run a fresh-context red-team audit, and pass `overlord_check.py ratchet` + `subtract`."*
3. **`L3` Full Overlord Arena**: *"Use `overlord-mode` at tier `L3` with `<domain>`. Draft a neutral 4-Part Brief, run 2–3 isolated Git worktree candidates, score with a cold reviewer, graft the strongest mechanisms, prove core invariants, and prune losing worktrees."*
