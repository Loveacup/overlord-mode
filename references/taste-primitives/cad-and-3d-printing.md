# Domain Taste Primitives: Parametric CAD & 3D Printing (FDM / SLA)

High-compression mechanical design and additive manufacturing primitives. Every printable model is an anisotropic structural artifact: choose orientation, clearances, and wall geometry deliberately, and document active exclusions in Block 2 of your 4-Part Brief.

---

## 1. Core Primitives

### `layer-line tensile orientation`
- **Definition**: Orient the print plane so continuous extruded filament paths run parallel to primary tensile and bending loads rather than placing inter-layer Z-bonds in peel or cleavage tension.
- **When to activate**: Load-bearing brackets, clips, hooks, hinges, gears, and cantilevered mounts.
- **Genre / Trade-off Conflict Warning**: Clashes with **cosmetic top-surface finish or zero-support flat-bed placement** when tipping a part 45–90 degrees for strength introduces stair-stepping on visible faces or requires sacrificial stabilizing fins.

### `support-free overhang angles`
- **Definition**: Slope downward-facing external and internal surfaces at 45 degrees or steeper from horizontal (or chamfer horizontal roof transitions) so perimeters self-support cleanly without scaffolding.
- **When to activate**: Enclosures, internal ducts, threaded housings, and batch-printed functional parts where support removal mars mating surfaces.
- **Genre / Trade-off Conflict Warning**: Clashes with **strictly orthogonal external industrial styling** where exact 90-degree downward ledges are non-negotiable and soluble/breakaway interface supports must be budgeted instead.

### `clearance/tolerance gradients`
- **Definition**: Parameterize distinct radial/axial air gaps by fit class on a calibrated FDM printer (e.g., `0.00–0.05mm` interference press fit, `0.12–0.18mm` snug locating slip fit, `0.25–0.40mm` free-running print-in-place hinge).
- **When to activate**: Multi-part assemblies, print-in-place mechanisms, dovetails, lids, and shaft bearings.
- **Genre / Trade-off Conflict Warning**: Clashes with **zero-clearance nominal CAD mates imported straight from CNC/injection-molding assemblies** — nominal `0.00mm` CAD mates fuse solid due to corner swell and extrusion die-swell.

### `stress-relief fillets`
- **Definition**: Replace sharp 90-degree internal corners with generous radii (or dogbone reliefs where square mating corners sit) to eliminate stress concentrations that initiate inter-layer crack propagation.
- **When to activate**: Cantilever bases, boss roots, L-brackets, snap-arm roots, and shaft shoulders.
- **Genre / Trade-off Conflict Warning**: Clashes with **flush square mating pockets** unless recessed relief undercuts ("T-bone"/"dogbone" fillets) clear the mating part's sharp corner, and avoid bottom-edge external fillets on the build plate (use chamfers up to 45 degrees first so the bottom curl does not sag as an extreme overhang).

### `bed adhesion & warp mitigation`
- **Definition**: Round sharp base-plate footprint corners (3–5mm or larger XY radius), break long solid base slabs with expansion ribs/relief slots, or add mouse-ear tabs to counter thermal contraction curling.
- **When to activate**: Large-footprint enclosures, ABS/ASA/PC/PA engineering filaments, and long thin rails.
- **Genre / Trade-off Conflict Warning**: Clashes with **razor-sharp square external box corners touching the build plate** and full-perimeter brims on intricate toothed gears where deburring distorts involute tooth profiles.

### `bridging & step-hole geometry`
- **Definition**: Convert floating counterbored vertical holes (which print mid-air circles over voids) into two-stage rectilinear sacrificial bridges (square -> octagon -> circle stepped by 1 layer height) or teardrop horizontal bores.
- **When to activate**: Counterbored bolt bosses printed upside-down, horizontal shaft bores, and internal cable channels.
- **Genre / Trade-off Conflict Warning**: Clashes with **optical/fluid-seal O-ring bores** requiring uninterrupted true-circular machined wall finishes without teardrop crowns or stepped bridge shoulders.

### `print-time vs stiffness trade-off`
- **Definition**: Increase perimeter shell count and external rib depth (bending moment of inertia scales cubically with height, `I ~ h^3`) rather than cranking rectilinear infill from 25% to 90%, capturing 3x bending stiffness per gram and minute spent.
- **When to activate**: Structural frames, robotics plates, fixture jigs, and large functional enclosures.
- **Genre / Trade-off Conflict Warning**: Clashes with **local compressive crush pads under high-torque bolt heads** where 100% solid local modifier cylinders around fasteners are still required to prevent creep relaxation.

### `first-layer elephant-foot chamfer`
- **Definition**: Apply a `0.4–0.8mm` x 45-degree chamfer around all bottom-layer perimeter edges (including internal bores and gear teeth) to prevent first-layer squish from flaring outside functional tolerances.
- **When to activate**: Print-in-place gears, sliding dovetails, tight press-fit pockets, and flush mating halves.
- **Genre / Trade-off Conflict Warning**: Clashes with **micro-footprint pins (under `2.5mm` diameter)** where removing a `0.6mm` rim starves first-layer bed contact area and causes mid-print detachment.

### `compliant snap-fit strain bounds`
- **Definition**: Size cantilever hook length `L`, root thickness `t`, and deflection `y` so peak bending strain `epsilon ~= (1.5 * t * y) / (L * L)` stays strictly below the polymer's elastic yield threshold (e.g., `<= 1.5%` for brittle PLA, `<= 3.5%` for PETG/PA) with tapered thickness profiles.
- **When to activate**: Tool-less battery doors, enclosure latches, rail clips, and modular quick-connects.
- **Genre / Trade-off Conflict Warning**: Clashes with **short stubby thick hooks and Z-axis vertical snap arms** — making a snap hook thicker to "strengthen" it linearly increases bending strain at fixed deflection and snaps it immediately, especially across Z layers.

### `heat-set insert boss sizing`
- **Definition**: Dimension thermoplastic bosses with stepped lead-in counterbores, cold-flow relief wells at the base, and `>= 1.8–2.2x` insert-OD outer wall diameter so molten brass displacement anchors securely without splitting perimeters.
- **When to activate**: Repeatedly disassembled M2–M6 machine-screw joints in enclosures and mechanical subassemblies.
- **Genre / Trade-off Conflict Warning**: Clashes with **ultra-thin industrial bezel walls** where captive hex-nut side slots or through-bolts outperform undersized bosses that bulge visible exterior faces.

### `anisotropic shear avoidance`
- **Definition**: Transfer high shear and torque loads across printed pins/shafts using off-the-shelf steel dowel pins, machine screws, or axially compressed multi-perimeter bosses rather than pure Z-printed plastic studs.
- **When to activate**: Small-diameter axles (under `6mm`), planetary gear carrier pins, and high-torque knob couplings.
- **Genre / Trade-off Conflict Warning**: Clashes with **100%-printed zero-hardware constraints** — if metal fasteners are forbidden, split the pin horizontally as a separate flat-printed locking key/dowel rather than printing a vertical Z-post.

### `nozzle-multiple wall thickness`
- **Definition**: Model thin walls as exact multiples of slicer extrusion line width (e.g., `2 * 0.42mm = 0.84mm` or `4 * 0.42mm = 1.68mm`) so Arachne/classic perimeter generators avoid hollow gap-fill vibration passes.
- **When to activate**: Thin-walled shells, ducts, gridfinity/organizer dividers, flexures, and high-throughput batch parts.
- **Genre / Trade-off Conflict Warning**: Clashes with **multi-nozzle-agnostic designs (`0.4mm` vs. `0.6mm` vs. `0.8mm`)** unless wall thickness is parameterized directly from a `line_width` CAD variable.

---

## 2. Pairing & Conflict Matrix

| Part Archetype | High-Synergy Pairings | Direct Conflicts (Do Not Stack Blindly) |
| :--- | :--- | :--- |
| **Print-in-Place Mechanism / Gear** | `clearance/tolerance gradients`, `first-layer elephant-foot chamfer`, `support-free overhang angles` | Full-perimeter brims on teeth, `0.00mm` nominal CAD clearances |
| **Load-Bearing Bracket / Clip** | `layer-line tensile orientation`, `stress-relief fillets`, `compliant snap-fit strain bounds`, `print-time vs stiffness trade-off` | Z-axis vertical snap arms, bottom-layer rounded external fillets (use 45-degree chamfer at bed) |
| **Large Serviceable Enclosure** | `bed adhesion & warp mitigation`, `heat-set insert boss sizing`, `bridging & step-hole geometry`, `nozzle-multiple wall thickness` | Sharp unfilleted base-plate corners in ABS/ASA, floating mid-air counterbores |
