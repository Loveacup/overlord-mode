# Domain Taste Primitives: Visual Systems, Diagrams & Infographics

High-compression visual engineering primitives for architecture diagrams, executive infographics, data dashboards, slide decks, and social technical cards.

---

## 1. Core Primitives

### `visual anchors`
- **Definition**: Establish one dominant high-contrast geometric or typographic focal element per viewport so the viewer's eye locks onto an unambiguous entry coordinate within 200ms.
- **When to activate**: Hero architecture diagrams, dashboard summary headers, poster/slide compositions, and social technical cards.
- **Genre / Trade-off Conflict Warning**: Clashes with **equal-weight exploratory correlation matrices (`small-multiples comparability`)** where over-amplifying one cell biases impartial cross-panel inspection.

### `thumbnail silhouette readability`
- **Definition**: Ensure primary grouping shapes, directional arrows, and headline numerals remain legible when downsampled to a 160px-wide mobile preview or squinting test.
- **When to activate**: Social feed infographics, documentation architecture overviews, icon sets, and slide thumbnails.
- **Genre / Trade-off Conflict Warning**: Clashes with **hairline 1px dense schematic blueprints and full-bleed 4K wall posters** designed exclusively for close-range zoom inspection.

### `whitespace breathing ratio`
- **Definition**: Reserve at least 30–45% of canvas area as intentional open negative space so structural clusters separate via spatial proximity rather than heavy border boxes.
- **When to activate**: Executive briefings, landing interfaces, editorial infographics, and conceptual system maps.
- **Genre / Trade-off Conflict Warning**: Clashes with **high-density financial trading terminals and NOC telemetry walls** where operators demand maximum simultaneous metric visibility without scrolling.

### `typographic hierarchy`
- **Definition**: Enforce a strict 3-tier modular scale (display anchor, section/label head, body/caption) using deliberate weight and size ratios (`>= 1.33x`) rather than arbitrary ad-hoc font sizes.
- **When to activate**: Every text-bearing diagram, UI view, report, and technical chart.
- **Genre / Trade-off Conflict Warning**: Clashes with **decorative multi-font collage aesthetics** or over-flattened monochrome tables where every header, unit, and value shares identical size and weight.

### `grid/baseline alignment`
- **Definition**: Snap all container edges, node centers, connector turns, and text baselines to an underlying integer spatial grid (e.g., 4px/8px subdivisions) to eliminate sub-pixel visual jitter.
- **When to activate**: Dashboards, Mermaid/SVG node-link diagrams, bento cards, and tabular layouts.
- **Genre / Trade-off Conflict Warning**: Clashes with **force-directed organic network graphs** where geographic or spring-energy distances encode mathematical meaning that rigid orthogonal snapping would distort.

### `semantic contrast`
- **Definition**: Reserve high-chroma accent colors strictly for state meaning (anomaly, critical bottleneck, winning metric, active path) against a neutral monochrome/slate structural substrate.
- **When to activate**: Incident dashboards, diff visualizations, benchmark comparisons, and call-flow bottleneck diagrams.
- **Genre / Trade-off Conflict Warning**: Clashes with **rainbow categorical palettes** — assigning saturated red/green/amber arbitrarily to neutral service boxes tricks readers into seeing false alerts.

### `focal flow`
- **Definition**: Choreograph reading sequence along a single continuous vector (left-to-right causal spine, top-to-bottom funnel, or numbered radial sequence) free of backward crossing edges.
- **When to activate**: Pipeline architectures, state lifecycles, user journeys, and root-cause timelines.
- **Genre / Trade-off Conflict Warning**: Clashes with **cyclic feedback control loops** unless the forward path sits on the primary axis and the feedback return arc is visually subordinated below or above the spine.

### `anti-clutter budget`
- **Definition**: Cap distinct node count (`<= 9–12` primary nodes per diagram), connector crossings (`-> 0`), and legend indirection (label lines directly instead of forcing key lookups).
- **When to activate**: Architecture overviews, README diagrams, slide visuals, and decision trees.
- **Genre / Trade-off Conflict Warning**: Clashes with **exhaustive auto-generated dependency dumps** — split deep 60-node topologies into a zoomed-out L1 system map plus per-subsystem L2 detail views instead.

### `data-ink ratio`
- **Definition**: Strip non-informational chartjunk (3D bevels, drop shadows, heavy gridlines, redundant dual borders, decorative gradients) so nearly every rendered pixel encodes data or grouping structure.
- **When to activate**: Quantitative charts, `hyperfine` benchmark plots, latency percentiles, and scientific figures.
- **Genre / Trade-off Conflict Warning**: Clashes with **tactile skeuomorphic marketing hero illustrations** where atmospheric lighting or depth cues serve brand mood rather than quantitative precision.

### `chromatic restraint`
- **Definition**: Constrain the active palette to 1 neutral ramp (3–4 lightness stops), 1 primary brand/focus hue, and at most 1–2 semantic counter-hues verified against WCAG AA/color-blindness contrast.
- **When to activate**: Technical documentation suites, multi-chart reports, and UI component systems.
- **Genre / Trade-off Conflict Warning**: Clashes with **high-cardinality categorical heatmaps (>8 distinct series)** where collapsing series into "top 3 highlighted + gray context curves" is required before chromatic restraint holds.

### `small-multiples comparability`
- **Definition**: Repeat an identical miniature chart frame with locked axis scales across facets (candidates, regions, services) so structural divergence pops out via direct spatial comparison.
- **When to activate**: `Arena` candidate benchmark comparisons, multi-host latency distributions, and cohort trends.
- **Genre / Trade-off Conflict Warning**: Clashes with **per-panel auto-scaled axes** — auto-scaling each facet independently creates deceptive visual slopes across orders-of-magnitude differences.

### `aspect-ratio resilience`
- **Definition**: Compose modular layout blocks within tested container ratios (`16:9` slides, `4:5` mobile feeds, `1:1` cards, responsive fluid docs) without truncating labels or crushing line lengths.
- **When to activate**: Cross-channel technical publishing (README + slide + social summary) and responsive embedded HTML visuals.
- **Genre / Trade-off Conflict Warning**: Clashes with **wide panoramic horizontal timelines (`4:1`)** forced directly into narrow mobile portrait columns without pivoting orientation to a vertical spine.

---

## 2. Pairing & Conflict Matrix

| Artifact Type | High-Synergy Pairings | Direct Conflicts (Do Not Stack Blindly) |
| :--- | :--- | :--- |
| **System Architecture Diagram** | `focal flow`, `anti-clutter budget`, `semantic contrast`, `grid/baseline alignment` | Exhaustive 50-node raw graph dumps, rainbow decorative box fills |
| **Quantitative Benchmark Report** | `data-ink ratio`, `small-multiples comparability`, `chromatic restraint`, `typographic hierarchy` | Per-facet auto-scaled Y-axes, 3D/gradient bar embellishments |
| **Social / Executive Summary Card** | `visual anchors`, `thumbnail silhouette readability`, `whitespace breathing ratio`, `aspect-ratio resilience` | Hairline 8pt dense schematics, external multi-item color legends |
