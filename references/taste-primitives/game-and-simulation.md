# Domain Taste Primitives: Game Design & Real-Time Simulation

High-compression feel, spatial architecture, systemic physics, and economy balance primitives. Never stack arcade generosity onto hardcore simulation blindly: check every **Genre / Trade-off Conflict Warning** and record active exclusions in Block 2 of your 4-Part Brief.

---

## 1. Combat, Movement & Moment-to-Moment Feel

### 1. `favor the shooter`
- **Definition**: Resolve hit registration by rewinding server hitbox history to the firing client's perceived timestamp (within a bounded latency cap) so on-screen aim connects reliably.
- **When to activate**: Fast-paced networked shooters and action games where unresponsive local shots ruin weapon feel.
- **Genre / Trade-off Conflict Warning**: Clashes with **tight corner-peeking tactical sims and high-latency uncapped lobbies** — without a strict rewind ceiling (~120–150ms), defenders experience infuriating "shot behind solid cover" deaths.

### 2. `bullet magnetism`
- **Definition**: Subtly bend projectile trajectories or expand effective hurtbox capsules within a narrow angular cone when the reticle passes near a valid target.
- **When to activate**: Gamepad shooters, high-mobility aerial combat, and PvE power-fantasy horde action.
- **Genre / Trade-off Conflict Warning**: Clashes with **raw mouse-precision competitive esports shooters and ballistic sniping sims** where pixel-exact aim skill differentiation must remain unassisted.

### 3. `hit confirmation`
- **Definition**: Deliver synchronized multi-sensory micro-feedback (reticle tick, crisp transient audio click, target flash, or 2-frame hitstop) within 1 frame of damage registration.
- **When to activate**: Almost any combat, harvesting, or rhythm interaction requiring clear causal feedback over visual clutter.
- **Genre / Trade-off Conflict Warning**: Clashes with **fog-of-war hardcore mil-sims and stealth ambush horror** where confirming blind wall-bangs or distant artillery kills leaks tactical intelligence the player has not earned.

### 4. `air strafing`
- **Definition**: Allow airborne directional input perpendicular to velocity to rotate and mildly accelerate the movement vector rather than clamping mid-air trajectory to a fixed ballistic arc.
- **When to activate**: Arena shooters, expressive 3D platformers, and speedrun-friendly movement sandboxes.
- **Genre / Trade-off Conflict Warning**: Clashes with **committed-jump tactical horror and realistic grounded platformers** (e.g., *Castlevania*-style commitment) where jump commitment is the core spatial hazard.

### 5. `momentum preservation`
- **Definition**: Carry accumulated kinetic velocity cleanly across state transitions (slide-to-jump, grapple release, slope landing) instead of resetting speed to a flat walk cap.
- **When to activate**: Flow-state traversal games, skate/parkour sims, and expressive physics action titles.
- **Genre / Trade-off Conflict Warning**: Clashes with **grid-strict puzzle platformers and tight corridor level geometry** not authored for 3x baseline traversal speeds, causing out-of-bounds sequence breaks.

### 6. `coyote time`
- **Definition**: Permit a jump input to succeed for a brief grace window (~60–120ms) after the character walks off a ledge without jumping.
- **When to activate**: Responsive 2D/3D platformers and action-adventure traversal to eliminate "my jump got eaten at the pixel edge" frustration.
- **Genre / Trade-off Conflict Warning**: Clashes with **frame-strict simulation platformers and competitive ledge-duel fighters** if the window exceeds ~120ms and makes characters visibly jump off empty air.

### 7. `input buffering`
- **Definition**: Cache button presses (jump, dodge, parry, combo continuation) entered ~80–150ms before landing or recovery completes and trigger them automatically on the first actionable frame.
- **When to activate**: Character action games, platformers, fighting games, and soulslike combat loops.
- **Genre / Trade-off Conflict Warning**: Clashes with **punishing panic-roll traps when buffer windows are overly long (>250ms)** — players get locked into stale dodge rolls they regretted half a second ago.

### 8. `weight transfer`
- **Definition**: Shift suspension compression, tire traction budgets, or character center-of-mass inertia dynamically during acceleration, braking, and cornering.
- **When to activate**: Sim-cade/sim racing, mech locomotion, and heavy melee/monster combat where mass must feel tangible.
- **Genre / Trade-off Conflict Warning**: Clashes with **twitch zero-inertia bullet-hell dodgers and arena shooters** where instant full-speed directional reversals are mandatory to survive dense projectile patterns.

### 9. `drift forgiveness`
- **Definition**: Widen slip-angle stability thresholds and inject subtle counter-steer damping during high-angle slides so players hold dramatic drifts without spinning out uncontrollably.
- **When to activate**: Arcade/sim-cade racers, kart games, and high-speed vehicular action.
- **Genre / Trade-off Conflict Warning**: Clashes with **hardcore motorsport tire-physics simulators** where razor-thin slip curves and spinout punishment define mastery.

### 10. `active ragdolls`
- **Definition**: Blend procedural joint-motor target poses with live rigid-body physics collisions so characters stumble, brace, and react dynamically to impacts instead of switching to pre-baked death animations.
- **When to activate**: Slapstick physics brawlers, immersive reactive combat, and chaotic co-op sandboxes.
- **Genre / Trade-off Conflict Warning**: Clashes with **deterministic rollback-netcode fighting games and frame-exact parry action** where unpredictable limb entanglement corrupts hitbox readability.

---

## 2. Audio, Readability, UI & Onboarding

### 11. `sound occlusion`
- **Definition**: Low-pass filter, attenuate, and diffract sound emitters dynamically based on intervening wall thickness, portal openings, and material acoustic absorption.
- **When to activate**: Tactical shooters, stealth games, survival horror, and multi-floor indoor arenas where vertical/room localization is life-or-death.
- **Genre / Trade-off Conflict Warning**: Clashes with **top-down arcade action and CPU-constrained mobile swarms** where raycasted acoustic portals add overhead without aiding flat-plane gameplay.

### 12. `audio prioritization`
- **Definition**: Score concurrent sound events dynamically by lethality and player threat vector, culling ambient/cosmetic emitters so critical cues (sniper charge, flanker footsteps, grenade pin) always retain voice channels.
- **When to activate**: High-entity-count horde shooters, MOBAs, RTS battles, and co-op chaos games.
- **Genre / Trade-off Conflict Warning**: Clashes with **purely chronological voice stealing** or atmospheric walking sims where sudden ambient cutoffs break environmental immersion.

### 13. `audio ducking`
- **Definition**: Temporarily attenuate background music and non-lethal ambient buses via sidechain compression whenever critical dialogue, threat telegraph cues, or `hit confirmation` transients fire.
- **When to activate**: Narrative action sequences, boss fights with audio telegraphs, and tactical team callouts.
- **Genre / Trade-off Conflict Warning**: Clashes with **rhythm-action games and score-driven crescendo setpieces** where pumping or dipping the music track disrupts beat synchronization.

### 14. `silhouette readability`
- **Definition**: Design distinct outer contour shapes, posture profiles, and value contrasts so every unit class, weapon threat, or interactive prop identifies unambiguously inside a 3-pixel-rim grayscale thumbnail.
- **When to activate**: Class-based PvP shooters, MOBAs, bullet-hell enemies, and cosmetic skin pipelines.
- **Genre / Trade-off Conflict Warning**: Clashes with **camouflage-centric mil-sims (ghillie stealth) and unrestricted cosmetic particle/cape monetization** that erases class silhouettes.

### 15. `diegetic UI`
- **Definition**: Embed ammo counts, health state, navigation, and system status directly onto in-world artifacts (weapon holographic counters, suit spine rigs, cockpit gauges) rather than floating 2D HUD overlays.
- **When to activate**: Immersive survival horror, VR titles, spaceflight sims, and atmospheric first-person exploration.
- **Genre / Trade-off Conflict Warning**: Clashes with **high-APM competitive RTS/MOBA interfaces and dense spreadsheet strategy games** where scanning in-world gauges introduces fatal cognitive latency.

### 16. `invisible tutorial`
- **Definition**: Teach core mechanics wordlessly through safe gated level geometry, contrastive environmental affordances, and immediate low-stakes feedback loops before escalating hazard lethality.
- **When to activate**: Platformers, puzzle games, metroidvanias, and action openings where modal text popups kill pacing.
- **Genre / Trade-off Conflict Warning**: Clashes with **deep grand-strategy / complex 4X rulesets** whose non-spatial economic formulas require inspectable nested tooltips rather than spatial trial-and-error alone.

---

## 3. World Architecture & Systemic Simulation

### 17. `the 40 second rule (for open world games)`
- **Definition**: Space ambient micro-encounters, curiosities, or traversal puzzles so a player roaming in any cardinal direction hits a fresh point of engagement roughly every 40 seconds.
- **When to activate**: Theme-park open-world RPGs and action-adventure sandboxes aiming for brisk discovery cadence.
- **Genre / Trade-off Conflict Warning**: Clashes with **contemplative wilderness/desert journeys (*Shadow of the Colossus*-style negative space)** where meditative emptiness and scale make rare encounters monumental.

### 18. `visual weenies`
- **Definition**: Place towering, unmistakable landmark silhouettes (spires, smoking craters, floating monoliths) visible across zone horizons to orient navigation without forcing minimap stare.
- **When to activate**: Open-world exploration, theme-park hub levels, and minimap-free adventure games.
- **Genre / Trade-off Conflict Warning**: Clashes with **claustrophobic labyrinth horror and procedural subterranean crawlers** where disorientation and landmark scarcity are intentional tension drivers.

### 19. `sightlines`
- **Definition**: Carve deliberate visual corridors and occluders across level geometry to control engagement ranges, telegraph upcoming hazards, and prevent cross-map spawn sniping.
- **When to activate**: Competitive FPS maps, stealth infiltration sandboxes, and metroidvania shortcut reveals.
- **Genre / Trade-off Conflict Warning**: Clashes with **unrestricted destructible-terrain sandboxes** unless bedrock sightline blockers or fog/smoke mechanics counterbalance total cover erasure.

### 20. `systemic interactions`
- **Definition**: Model universal material properties and propagation rules (fire spreads across dry grass, electricity conducts through puddles, wind carries poison clouds) rather than hard-coding one-off scripted triggers.
- **When to activate**: Immersive sims, survival sandboxes, tactical RPGs, and emergent puzzle adventures.
- **Genre / Trade-off Conflict Warning**: Clashes with **tightly scripted cinematic setpieces and fragile quest NPCs** — emergent fire propagating into an unguarded quest hub can softlock narrative progression unless invariant guards protect critical state.

---

## 4. Progression, Economy & Dynamic Pacing

### 21. `loot gradient`
- **Definition**: Escalate item rarity tiers across monotonic color, sound-sting intensity, beam height, and affix budget brackets so drop value registers instantaneously on the ground.
- **When to activate**: ARPGs, looter-shooters, roguelikes, and extraction games.
- **Genre / Trade-off Conflict Warning**: Clashes with **horizontal-loadout tactical games and low-magic survival realism** where vertical stat inflation invalidates early gear and skill parity.

### 22. `variable ratio rewards`
- **Definition**: Distribute high-value drops or critical procs on an unpredictable probabilistic schedule around a tuned expected value to sustain repeat-run anticipation.
- **When to activate**: Replayable roguelite runs, boss farming loops, and procedural chest encounters.
- **Genre / Trade-off Conflict Warning**: Clashes with **competitive PvP tournament fairness and deterministic puzzle progression**; must never be weaponized for predatory real-money gambling loops, and needs a `pity timer` floor to prevent tail-luck misery.

### 23. `pity timer`
- **Definition**: Increment a hidden or visible bad-luck counter after every dry roll and monotonically boost probability (up to a guaranteed 100% ceiling at roll `N`) so unlucky streaks remain strictly bounded.
- **When to activate**: Any system using `variable ratio rewards`, crafting upgrades, or rare blueprint drops.
- **Genre / Trade-off Conflict Warning**: Clashes with **tradable open-market ultra-rares if pity state is exploitable via mule accounts** — tie pity state to non-transferable progression or account-bound drops.

### 24. `economy sink`
- **Definition**: Drain accumulated currency and materials continuously through desirable recurring expenditures (consumables, crafting rerolls, upkeep, prestige cosmetics) so late-game hyperinflation cannot collapse trade value.
- **When to activate**: Persistent MMOs, extraction shooters, city/colony builders, and long-campaign RPGs.
- **Genre / Trade-off Conflict Warning**: Clashes with **casual drop-in co-op action** when punitive durability/repair taxes bankrupt struggling players into unplayable softlocks (pair sinks with free baseline loadouts).

### 25. `encumbrance`
- **Definition**: Constrain carried inventory by mass, bulk slots, or mobility penalties to force meaningful triage regarding what gear enters and exits an expedition.
- **When to activate**: Extraction shooters, survival expeditions, horror resource management, and logistics sims.
- **Genre / Trade-off Conflict Warning**: Clashes with **fast-paced loot-pinata ARPGs (`loot gradient` + horde drops)** where stopping every 90 seconds to play inventory Tetris destroys combat flow.

### 26. `rubber banding`
- **Definition**: Scale trailing competitors' speed, resource catch-up bonuses, or power-up potency inversely with their gap behind the leader to keep multi-agent contests tense until the finale.
- **When to activate**: Party kart racers, casual arcade chases, and family board-game adaptations.
- **Genre / Trade-off Conflict Warning**: Clashes with **skill-pure esports racing and hardcore strategy ladders** where optimal early execution gets punished and sandbagging until the final lap becomes the degenerate dominant strategy.

### 27. `oneshot protection`
- **Definition**: Clamp any single incoming lethal hit received while above a high-health threshold (e.g., `>= 90%` HP) to leave the player at critical survival sliver HP with a brief invulnerability/telegraph window.
- **When to activate**: High-scaling roguelikes, horde shooters, and chaotic action RPGs where off-screen enemy damage spikes scale exponentially.
- **Genre / Trade-off Conflict Warning**: Clashes with **telegraphed tactical snipers/bosses and degenerate low-max-HP regen builds** — if rapid healing restores `> 90%` HP faster than hit cadence, players achieve functional immortality unless gated by a cooldown or multi-tick DoT bypass.

### 28. `AI director`
- **Definition**: Modulate enemy spawn density, special-threat composition, music tension, and recovery pickup drops dynamically based on real-time player stress telemetry (HP, ammo reserves, recent damage rate, stall duration).
- **When to activate**: Co-op horde campaigns, survival horror pacing, and dynamic defense missions.
- **Genre / Trade-off Conflict Warning**: Clashes with **speedrun leaderboards and fixed-layout mastery games (*Dark Souls*-style authored placement)** where memorizing deterministic enemy placements is the core skill loop.

---

## 5. Pairing & Conflict Matrix

| Genre / Pillar | Recommended Primitive Cluster | Explicit Exclusions (Clashes) |
| :--- | :--- | :--- |
| **Expressive Arena / Boomer Shooter** | `air strafing`, `momentum preservation`, `hit confirmation`, `silhouette readability`, `audio prioritization` | `encumbrance`, `weight transfer` (heavy inertia), `diegetic UI` (slow HUD reads) |
| **Competitive Tactical FPS** | `sightlines`, `sound occlusion`, `silhouette readability`, bounded `favor the shooter` | `bullet magnetism`, `rubber banding`, wall-bang `hit confirmation` |
| **Extraction / Survival Sandbox** | `encumbrance`, `economy sink`, `sound occlusion`, `systemic interactions`, `diegetic UI` | `rubber banding`, unthrottled `loot gradient` pinatas |
| **Action Roguelike / ARPG** | `input buffering`, `loot gradient`, `variable ratio rewards`, `pity timer`, cooldown-gated `oneshot protection` | Punitive `encumbrance`, softlock-inducing repair `economy sink` |
| **Open-World Adventure** | `visual weenies`, `the 40 second rule (for open world games)`, `invisible tutorial`, `coyote time` | Claustrophobic zero-landmark fog (unless localized to dungeon sub-biomes) |
