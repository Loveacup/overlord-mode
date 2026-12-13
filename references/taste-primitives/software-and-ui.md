# Domain Taste Primitives: Software Systems & Product UI

High-compression engineering primitives for distributed backends, CLI runtimes, and interactive user interfaces. Select only the primitives matching your invariant profile, and explicitly exclude clashing mechanisms in Block 2 of your 4-Part Brief.

---

## 1. Core Primitives

### `optimistic updates`
- **Definition**: Mutate local UI state immediately upon user intent using a reversible delta log before awaiting authoritative server confirmation.
- **When to activate**: Low-conflict collaborative actions (toggling flags, reordering items, local draft edits) where perceived sub-16ms responsiveness outweighs rare rollback flashes.
- **Genre / Trade-off Conflict Warning**: Clashes with **financial ledgers, scarce-inventory checkouts, and `fail-closed boundaries`** — never project fake confirmation when authority rejection is common or irreversible side effects depend on server validation.

### `idempotent retries`
- **Definition**: Attach a caller-generated deduplication token to every mutating command so repeated transport attempts execute the side effect at most once and return the original receipt.
- **When to activate**: Network boundaries, RPC queues, webhook consumers, and supervisor control loops (`--command-id`) subject to ambiguous timeouts.
- **Genre / Trade-off Conflict Warning**: Clashes with **stateless fire-and-forget telemetry** where storing deduplication keys costs more memory/latency than tolerating occasional duplicate samples.

### `backpressure`
- **Definition**: Propagate bounded queue capacity upstream via blocking, credit windows, or explicit slow-down signals so producers cannot outpace the slowest downstream consumer.
- **When to activate**: Streaming pipelines, log/event ingestion, worker pools, and I/O multiplexers where unbounded in-memory buffering causes OOM collapse.
- **Genre / Trade-off Conflict Warning**: Clashes with **hard real-time interactive loops and `load shedding`** — blocking the UI thread or live audio/sensor producer freezes the user experience when dropping stale frames is superior.

### `input buffering`
- **Definition**: Queue user keystrokes, pointer gestures, or command intents arriving during a busy transition and dispatch them deterministically on the first eligible frame or state ready tick.
- **When to activate**: Modal transitions, terminal/editor type-ahead, virtualized lists, and rapid keyboard navigation workflows.
- **Genre / Trade-off Conflict Warning**: Clashes with **destructive confirmation gates and stale-context actions** — replaying buffered clicks across a freshly opened destructive dialog triggers unintended deletions.

### `zero layout shift`
- **Definition**: Reserve deterministic bounding geometry (intrinsic aspect ratios, fixed skeleton slots, tabular numerals) upfront so asynchronous content hydration never displaces interactive targets.
- **When to activate**: Dashboards, streaming chat/code views, data tables, and action toolbars where shifting buttons cause misclicks.
- **Genre / Trade-off Conflict Warning**: Clashes with **highly variable user-generated masonry layouts** when true intrinsic dimensions are unknown ahead of render and fixed placeholders create cavernous dead space.

### `deterministic seeds`
- **Definition**: Drive every pseudo-random choice, schedule interleaving, jitter delay, and synthetic clock tick from a single logged integer seed so any execution trace replays identically.
- **When to activate**: Simulation harnesses, `0-Token` headless fuzzers (`OVERLORD_SEED`), distributed consensus tests, and randomized UI stress drivers.
- **Genre / Trade-off Conflict Warning**: Clashes with **cryptographic nonces, session tokens, and production backoff jitter** — never reuse deterministic PRNG streams where unpredictability or herd desynchronization is required.

### `fail-closed boundaries`
- **Definition**: Reject malformed schemas, missing permissions, ambiguous types (such as boolean values masquerading as integers), or unavailable policy engines immediately with a distinct error exit rather than coercing defaults.
- **When to activate**: Trust boundaries, CLI gatekeepers (`exit 2`), authz middleware, payment authorization, and manifest parsers.
- **Genre / Trade-off Conflict Warning**: Clashes with **`graceful degradation` on non-critical read paths** — failing an entire documentation page closed because an optional analytics widget returned malformed JSON harms availability needlessly.

### `statechart legality`
- **Definition**: Encode finite states and allowed transitions explicitly as an exhaustive table or sum type so illegal intermediate combinations (`isLoading && isSucceeded && hasError`) are unrepresentable.
- **When to activate**: Multi-step wizards, connection lifecycles, task supervision machines, and payment/order state workflows.
- **Genre / Trade-off Conflict Warning**: Clashes with **trivial single-boolean leaf toggles** where ceremonial state-machine boilerplate obscures 5 lines of direct logic (`L1` anti-bloat rule).

### `progressive disclosure`
- **Definition**: Surface only the primary 80%-frequency controls and high-signal summaries initially, deferring advanced parameters, raw receipts, and secondary adapters behind intentional expansion or on-demand routing.
- **When to activate**: Complex developer tools, dense configuration panels, CLI `--help` hierarchies, and multi-adapter agent skills.
- **Genre / Trade-off Conflict Warning**: Clashes with **emergency operator consoles and cockpit telemetry** where hiding critical override switches or alarm metrics behind a second click increases incident MTTR.

### `load shedding`
- **Definition**: Drop excess or low-priority requests immediately at ingress once concurrency or latency budgets breach a hard watermark so admitted work completes within SLA.
- **When to activate**: Public API gateways, search type-ahead endpoints, and live preview compilers under burst traffic.
- **Genre / Trade-off Conflict Warning**: Clashes with **lossless audit logs and `backpressure`-driven batch ETL** where every record must be durably processed rather than discarded.

### `monotonic state versioning`
- **Definition**: Stamp every authoritative state snapshot with a strictly increasing generation counter (or Lamport/vector version) and discard out-of-order responses whose version trails the local high-water mark.
- **When to activate**: Concurrent search-as-you-type queries, multi-tab sync, websocket delta streams mixed with REST snapshots, and `optimistic updates` reconciliation.
- **Genre / Trade-off Conflict Warning**: Clashes with **commutative CRDT counters/sets** where out-of-order deltas merge cleanly without discarding concurrent peer contributions.

### `structured process-group cancellation`
- **Definition**: Spawn child workloads inside an owned session/process group and propagate bounded `SIGTERM` -> grace poll -> `SIGKILL` teardown before reaping the leader PID so zero orphaned grandchildren leak pipes or CPU.
- **When to activate**: Subprocess test runners, CLI build supervisors, timeout watchdogs, and local dev-server managers.
- **Genre / Trade-off Conflict Warning**: Clashes with **intentionally detached background daemons** (`--keep-open` or long-lived user services) meant to survive parent worker exit.

### `graceful degradation`
- **Definition**: Isolate optional subsystems behind circuit breakers and static fallbacks so partial dependency outages reduce secondary richness without breaking the core user workflow.
- **When to activate**: Rich content feeds, optional enrichment sidecars (e.g., `tokei` falling back to pure-Python LOC counting), and third-party embeds.
- **Genre / Trade-off Conflict Warning**: Clashes with **`fail-closed boundaries` on security, correctness, or regression gates** — never "degrade gracefully" into reporting `PASS` when a required verification tool crashes.

---

## 2. Pairing & Conflict Matrix

| Anchor Primitive | High-Synergy Pairings | Direct Conflicts (Do Not Stack Blindly) |
| :--- | :--- | :--- |
| `optimistic updates` | `monotonic state versioning`, `idempotent retries`, `statechart legality` | `fail-closed boundaries` on irreversible/scarce mutations |
| `backpressure` | `structured process-group cancellation`, `statechart legality` | `load shedding` on the exact same real-time frame path |
| `fail-closed boundaries` | `statechart legality`, `deterministic seeds`, `idempotent retries` | `graceful degradation` on security or pass/fail gate verdicts |
| `zero layout shift` | `progressive disclosure`, `graceful degradation` | Unbounded dynamic masonry without intrinsic dimension metadata |
| `input buffering` | `statechart legality`, `optimistic updates` | Destructive modal confirmations without epoch/context reset |
