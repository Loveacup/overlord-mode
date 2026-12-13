# Adapter: Orca Multi-Bot & Worker Runtime (`adapters/orca-bots.md`)

Use this adapter when running `overlord-mode` inside Orca workspaces across generic orchestration roles (`Coordinator`, `Engineering Lead`, and `Read-only Heterogeneous Reviewer`).

> **Hard Boundary**: Inside an Orca worker dispatch (`ORCA_DISPATCH_ID` set), never invoke `call-cli` for write delegation; use native `orca orchestration` commands or workspace-scoped `swarm` primitives.

---

## 1. Role Topology

Keep role responsibilities sharply separated so implementation momentum never compromises adversarial verification:

- **`Coordinator`**: Owns problem framing, intensity tier selection (`L1`/`L2`/`L3`), cross-role arbitration, and final acceptance or escalation decisions.
- **`Engineering Lead`**: Executes or dispatches isolated `new-child` worktree candidates, runs empirical boot/drive checks, maintains `scripts/overlord_check.py` gates (`fuzz`, `snapshot`, `subtract`, `ratchet`), and manually grafts winning mechanisms.
- **`Read-only Heterogeneous Reviewer`**: Runs on a model family distinct from the `Engineering Lead`, receives zero authoring scratchpads, and executes cold degenerate-strategy ("disgusting rat"), `limit ± 1`, and untouched-caller blast-radius audits without mutating repository files.

---

## 2. Parallel `Arena` Dispatch in Orca (`L3`)

### Option A — Managed Child Worktree Workers (`orca orchestration worker-start`)
Launch each `Arena` candidate in its own isolated `new-child` worktree. Always inspect the runtime catalog first and explicitly pass both `--model <provider-model-id>` and `--effort <level>` (never silently omit `--model`):

```sh
orca orchestration worker-start \
  --environment local \
  --worktree new-child \
  --repo <repo> \
  --name arena-cand-a \
  --agent <agent-a> \
  --model <provider-model-id-a> \
  --effort high \
  --spec-file overlord-artifacts/arena-brief.md \
  --json

orca orchestration worker-start \
  --environment local \
  --worktree new-child \
  --repo <repo> \
  --name arena-cand-b \
  --agent <agent-b> \
  --model <provider-model-id-b> \
  --effort high \
  --spec-file overlord-artifacts/arena-brief.md \
  --json
```

### Option B — Native Swarm Workers
When operating inside an active swarm session:
- Spawn concurrent write candidates with `workspace: "share"` or `workspace: "branch"` so file edits and builds remain isolated.
- Spawn rubric evaluators and red-team auditors with `workspace: "inherit"` (strictly read-only).
- **Critical**: Commit or graft winning edits into your primary working tree **before** calling `kill` on any `share` or `branch` worker, because `kill` permanently deletes the worker's isolated workspace.

---

## 3. Cross-Bot Heterogeneous Red-Team Review & Bounded Convergence

Send a self-contained audit packet (target worktree path, base commit SHA, invariants, empirical test receipts, and `git diff --stat`) to a `Read-only Heterogeneous Reviewer`:

```sh
orca orchestration send \
  --to bot:<reviewer-role> \
  --type question \
  --subject "L2/L3 Cold Red-Team Audit: <feature-or-branch>" \
  --body-file overlord-artifacts/audit-packet.md
```

### Bounded Convergence Protocol
1. **Round 1**: `Read-only Heterogeneous Reviewer` returns concrete exploit cases, `limit ± 1` counterexamples, or untouched-caller regressions (every finding must cite file/line and trigger conditions).
2. **Round 2**: `Engineering Lead` reproduces valid findings via `scripts/overlord_check.py fuzz` or a property-test `ratchet`, applies fixes, runs `subtract`, and sends updated proof receipts.
3. **Round 3 (Hard Cap)**: Final verification pass. If the `Engineering Lead` and `Read-only Heterogeneous Reviewer` still disagree after **3 rounds**, halt back-and-forth messaging and escalate both positions with empirical receipts to the `Coordinator`.

---

## 4. Repo-Local Empirical Verification Skills

When an application has non-trivial boot, seed-database, headless-browser, or CLI healthcheck sequences, codify them once as a reusable repository-local skill at:

```text
<repo>/.agents/skills/verify-<app>/SKILL.md
```

- Always store project verification skills under `<repo>/.agents/skills/verify-<app>/SKILL.md` (never under `.cursor/skills/`).
- Keep the skill deterministic: exact startup command, readiness probe, `scripts/overlord_check.py` gates, and guaranteed teardown of background processes.
- For public repositories where `.agents/` is local-only, check `.gitignore` policy before staging `.agents/`.

---

## 5. Offloading High-Concurrency `0-Token` CPU Fuzzing to Paired Hosts

Large `L3` deterministic seed sweeps (`10,000+` seeds) or bounded exhaustive state-space checks are pure CPU workloads that consume zero LLM tokens. When the local workstation is thermally or CPU constrained, offload headless fuzzing to a paired Orca host:

```sh
# Dispatch a dedicated CPU fuzz/benchmark worker on a paired server
orca orchestration worker-start \
  --on <paired-server> \
  --worktree new-child \
  --repo <repo> \
  --name l3-seed-sweep \
  --agent <agent> \
  --model <provider-model-id> \
  --effort medium \
  --spec-file overlord-artifacts/fuzz-sweep-spec.md \
  --json

# Or request an empirical benchmark / fuzz receipt from a peer role on a paired client
orca orchestration send \
  --on-client <paired-client> \
  --to bot:<peer-role> \
  --type question \
  --subject "Run 10k-seed deterministic fuzz sweep" \
  --body-file overlord-artifacts/fuzz-request.md
```

Return the resulting `fuzz-manifest.json` and `snapshot.json` artifacts so any failure seed can be replayed deterministically (`--replay`) on any machine.
