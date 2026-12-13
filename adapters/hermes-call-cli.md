# Adapter: Hermes & Cross-CLI Fleet (`adapters/hermes-call-cli.md`)

Use this adapter when orchestrating heterogeneous multi-vendor CLI agents from Hermes or a standalone terminal via `call-cli` v2 (`@botiverse/oar` microkernel).

---

## 1. Fail-Closed Anti-Nesting Guard (Mandatory Check First)

Before invoking `call-cli`, verify your runtime environment variables:

- **Orca Dispatch Fail-Closed Rule**: When `ORCA_DISPATCH_ID` is set in the environment, `call-cli` fail-closes with **exit code `5`** on write-enabled `work` tasks:
  > *"Orca dispatch cannot delegate write work through call-cli. Use Orca orchestration worker-start."*
  Inside an active Orca worker dispatch, **never** invoke `call-cli`; route through `adapters/orca-bots.md` (`orca orchestration worker-start`) instead.
- **Recursion Depth Guard**: When `CALL_CLI_DEPTH >= 1`, nested `call-cli` calls also fail closed with **exit code `5`** unless `--allow-nested` is explicitly passed for bounded read-only consultations.

---

## 2. Fleet Discovery & Readiness Probes

Discover healthy members, vendor diversity, control capabilities (`T1_live_steer` vs. `T2_cancel_resume`), and live model catalogs before dispatching an `Arena` or red-team review:

```sh
# Inspect orchestration contract, caller exclusion (--me), and registered members
call-cli guide --me claude --json

# Probe live member binaries, auth state, and transport readiness
call-cli doctor --live --json

# Query live model IDs and supported transport mode (rpc or acp) for a member
call-cli models codex --mode rpc --json
```

---

## 3. Scenes & Access Modes

`call-cli` separates quick synchronous/bounded read-only consultations (`cast`) from supervised long-running tasks (`start` + `watch`):

| Verb | Scene | Access Mode | Default Rounds | Key Contract & Guard |
| :--- | :--- | :--- | :--- | :--- |
| `cast` | `ask` | Read-only | 1 | Fast independent second opinion; enforces `guard.readonly_violation_files`. |
| `cast` | `check` | Read-only | 2 | Fact-check invariants, edge cases, or assumptions with follow-up verification. |
| `cast` | `review` | Read-only | 2 (`diff: true`) | Cold code/diff audit (`--diff <base-ref>` optional); fails guard if any file is mutated. |
| `start` | `plan` | Read-only | 2 | Supervised architectural design or formal invariant extraction without file edits. |
| `start` | `work` | Write-enabled | 1 | Supervised implementation in target `cwd`; requires a **clean Git working tree** unless `--allow-dirty` is passed. |

---

## 4. Parallel `Arena` Candidate Launch (`L3`)

Create one clean Git worktree per candidate, write a neutral 4-Part Brief (`brief.md`) containing **zero** author drafts or implementation hints, and launch heterogeneous members in parallel:

```sh
REPO_NAME="$(basename "$(pwd -P)")"
git worktree add "../${REPO_NAME}-arena-a" -b arena/cand-a HEAD
git worktree add "../${REPO_NAME}-arena-b" -b arena/cand-b HEAD

# Launch Candidate A and Candidate B on distinct runtimes/models
call-cli start work "../${REPO_NAME}-arena-a" @overlord-artifacts/brief.md \
  --to codex --me hermes --model <model-id-a> --effort high --json

call-cli start work "../${REPO_NAME}-arena-b" @overlord-artifacts/brief.md \
  --to claude --me hermes --model <model-id-b> --effort high --json
```

---

## 5. Supervision & Control Loop (`watch` / `pulse` / `steer` / `intervene` / `answer` / `close`)

Supervise active `plan` and `work` tasks reactively rather than blind sleeping:

```sh
# Block until a lifecycle event occurs (milestone, question, churn, or done)
call-cli watch <task_id> --until milestone,question,churn,done --timeout 180 --json

# Non-blocking status snapshot across one or all active tasks
call-cli pulse <task_id> --json
call-cli pulse --json

# Live mid-turn guidance (ONLY for T1_live_steer members; T2_cancel_resume rejects steer)
call-cli steer <task_id> 'Enforce Decimal arithmetic on percentage boundaries.' \
  --command-id steer-decimal-01 --json

# Cancel-and-resume redirection for T2_cancel_resume members
call-cli intervene <task_id> 'Abort mock harness; run against real subprocess.' \
  --command-id intervene-real-proc-01 --json

# Reply to a pending worker question (reuse --command-id across retries for idempotency)
call-cli answer <task_id> 'Fail closed with exit code 2 on malformed JSON.' \
  --question-id <q_id> --command-id ans-exit2-01 --json

# Finalize a completed task and collect receipts + file modification guards
call-cli close <task_id> --json

# Cancel and abandon an eliminated Arena candidate before removing its worktree
call-cli close <losing_task_id> --abandon --json
```

---

## 6. Heterogeneous Cold Red-Team Review (`cast review`)

Always select an installed reviewer from a **different model vendor** than the author (`--me <author-member> --to <different-vendor-member>`, choosing from registered members reported by `call-cli guide --json` such as `claude`, `codex`, `antigravity`, `agy`, `kiro`, `omp`, `pi`, or `hermes`) so correlated blind spots do not pass undetected:

```sh
call-cli cast review "../${REPO_NAME}-arena-a" @overlord-artifacts/audit-brief.md \
  --me codex \
  --to claude \
  --diff main \
  --json
```

- Inspect `guard.readonly_violation_files` in the JSON receipt to confirm the reviewer stayed strictly read-only.
- Convert every confirmed `limit ± 1`, state-corruption, or untouched-caller finding into a deterministic seed in `scripts/overlord_check.py fuzz` or a property test verified by `scripts/overlord_check.py ratchet`.
