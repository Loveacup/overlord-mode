# Domain Taste Primitives: Technical Writing, Strategy & Social Distribution

High-compression prose and argument architecture primitives for technical RFCs, postmortems, essays, documentation, and high-signal social threads.

---

## 1. Core Primitives

### `first-pass self-evidence`
- **Definition**: Construct every sentence so an informed reader grasps its exact claim on a single forward pass without backtracking to untangle nested clauses, ambiguous pronouns, or buried verbs.
- **When to activate**: All technical documentation, READMEs, RFCs, executive memos, and public threads.
- **Genre / Trade-off Conflict Warning**: Clashes with **performative academic/legalistic hedging** and labyrinthine subordinate clauses designed to sound authoritative while obscuring accountability.

### `concrete primary anchors`
- **Definition**: Ground every abstract thesis immediately in an observable primary artifact — an exact command, p99 latency delta, commit diff, failure trace, or priced trade-off — within two sentences.
- **When to activate**: Architecture proposals, postmortems, benchmark writeups, and engineering blog posts.
- **Genre / Trade-off Conflict Warning**: Clashes with **vague thought-leadership platitudes** ("modern systems require scalable resilience") and NDA-bound external summaries unless scrubbed synthetic reproducers replace private traces.

### `upfront counter-evidence`
- **Definition**: State the strongest steelman objection, failure regime, or cost penalty of your own proposal near the top before an adversarial reader suspects omission bias.
- **When to activate**: Design RFCs, trade-off analyses, benchmark comparisons, and contrarian technical essays.
- **Genre / Trade-off Conflict Warning**: Clashes with **purely promotional puff copy** — if your goal is honest engineering persuasion, hiding failure modes destroys credibility with senior readers immediately.

### `anti-slop discipline`
- **Definition**: Purge synthetic filler tropes ("delve into", "it's not just X, it's Y", throat-clearing preambles, restating headings, symmetry-padded 3-adjective lists, and ungrounded superlatives).
- **When to activate**: Always — across technical docs, READMEs, commit messages, review reports, and social posts.
- **Genre / Trade-off Conflict Warning**: Clashes with **word-count padding quotas**; when little remains to say, end the section immediately rather than inflating prose to hit an arbitrary length.

### `emotional cadence / pacing tension`
- **Definition**: Alternate compact punchy declarative sentences that land verdicts with longer analytical sentences that unpack causal mechanisms, placing the sharpest word at the period.
- **When to activate**: Long-form technical essays, incident narratives, keynotes, and launch threads.
- **Genre / Trade-off Conflict Warning**: Clashes with **API reference tables and normative protocol specifications (RFC 2119 `MUST`/`SHALL`)** where monotonous structural uniformity reduces misinterpretation risk.

### `claim-to-evidence traceability`
- **Definition**: Pair every quantitative assertion, causal diagnosis, or external attribution with a verifiable reproduction command, primary source link, or raw receipt artifact.
- **When to activate**: Research briefs, audit verdicts, security advisories, and comparative benchmarks.
- **Genre / Trade-off Conflict Warning**: Clashes with **unverified memory recall and secondary summary hearsay** — if a number cannot be traced to a primary receipt, either measure it live or delete the number.

### `thesis-first inversion`
- **Definition**: Open with the governing conclusion, recommendation, or root cause in line one rather than narrating chronological discovery diaries before revealing the point.
- **When to activate**: Executive summaries, incident updates, PR descriptions, and worker completion reports.
- **Genre / Trade-off Conflict Warning**: Clashes with **mystery-driven narrative essays** where walking the reader step-by-step through a surprising debugging anomaly builds pedagogical insight (even there, keep the hook crisp).

### `falsifiable specificity`
- **Definition**: Phrase claims with concrete numeric thresholds, conditions, and failure criteria ("cuts median cold start from 420ms to 85ms on 1,000-file repos") so reality can prove or disprove them.
- **When to activate**: Performance claims, SLA specs, hypothesis briefs, and roadmap milestones.
- **Genre / Trade-off Conflict Warning**: Clashes with **unfalsifiable weasel words** ("significantly faster", "more robust", "enterprise-grade") that convey zero actionable engineering signal.

### `frictionless skimmability`
- **Definition**: Structure long documents so reading only headings, bold lead-in stems, code blocks, and comparison tables delivers 80% of the operational payload in under 30 seconds.
- **When to activate**: Runbooks, adapter guides, SDK references, and onboarding READMEs.
- **Genre / Trade-off Conflict Warning**: Clashes with **fragmented bullet-only soup** when complex causal trade-offs lose logical connectors — use tight prose paragraphs inside clean structural headings rather than 40 disconnected one-liners.

### `earned synthesis`
- **Definition**: Introduce a named mental model or coined abstraction only *after* walking through concrete instances that make the compression feel inevitable rather than pretentious.
- **When to activate**: Framework introductions, architectural manifestos, and deep-dive technical threads.
- **Genre / Trade-off Conflict Warning**: Clashes with **jargon-first neologism overload** — dropping five invented buzzwords in paragraph one alienates readers before any concrete utility is demonstrated.

---

## 2. Pairing & Conflict Matrix

| Document Genre | High-Synergy Pairings | Direct Conflicts (Do Not Stack Blindly) |
| :--- | :--- | :--- |
| **Normative Spec / Adapter Guide** | `first-pass self-evidence`, `falsifiable specificity`, `frictionless skimmability`, `anti-slop discipline` | Dramatic `emotional cadence / pacing tension`, mystery buildup |
| **Engineering RFC / Trade-off Memo** | `thesis-first inversion`, `upfront counter-evidence`, `concrete primary anchors`, `claim-to-evidence traceability` | Promotional hype, unanchored abstractions |
| **Technical Essay / Launch Thread** | `concrete primary anchors`, `emotional cadence / pacing tension`, `earned synthesis`, `anti-slop discipline` | Jargon-first neologisms, monotonous bureaucratic passive voice |
