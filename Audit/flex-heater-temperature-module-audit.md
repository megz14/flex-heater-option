# Flex Heater Temperature Module — SDL Design Audit

**Auditor role:** Self-Driving Lab (SDL) Reliability / Pre-Fabrication Review  
**Design under review:** Flex Heater + Metal Sleeve temperature module  
**Source documents:**
- `flex_heater_analysis.tex`
- `Temperature-Module_Flexheater_v1/references/temperature_module_design.tex`
- `Temperature-Module_Flexheater_v1/Temperature-Module_Flexheater_v1.py`

**Audit date:** 2025-06-23  
**Status:** Pre-fabrication critique — for Architect / designer response

---

## Executive summary

The flex-heater stack is **fabricable with off-the-shelf parts** and is **not over-engineered**. Thermal heat-up and hold are **conditionally viable** if process temperature is measured in the liquid (Pt100) and uniformity requirements are scoped appropriately for an early prototype.

**Primary risk for SDL integration:** The software can report thermal success (`T_process_C` at setpoint) while the physical heat path and vial registration drift. Mechanical registration, clamp integrity, and heat-path continuity are **not yet closed in software**.

The design documents acknowledge several requirements as **Partial**; this audit focuses on the failure modes behind those partial ratings and what must be proven on the bench before fabrication spend.

---

## The Pressure Points

Top 2–3 vulnerable physical and logic points in the current design:

1. **Glass–sleeve annular gap is a floating thermal joint, not a rigid constraint.**  
   The sleeve bore is sized at glass OD + **2.5 mm diametral** clearance, with a **woven fiber sheet** as the only compliant coupling. That stack cannot guarantee sub-0.5 mm vial position stability or uniform wall heat transfer over thermal cycling. It is intentionally loose for assembly, which works against both mechanical registration and thermal uniformity.

2. **M4 screw clamping through a 1 mm Kapton/silicone film is a crush-and-creep failure mode.**  
   Four corner pads with M4 screws through bakelite → heater → metal sleeve create **localized normal forces** on a thin, temperature-softening polymer. As PI/silicone creeps at 40–60 °C, contact pressure redistributes asymmetrically → **hot spots on the sleeve**, **cold bands at the seam**, and **slow Z drift** of the vial on the bakelite base.

3. **The control loop measures liquid T but the plant is a low-mass, side-heated, unstirred column with no active cooling.**  
   PID on an SSR driving 8–20 W into ~45 mm of heated band cannot deterministically hit 0.1 °C/min ramps *and* ±0.5 °C top–bottom uniformity *and* <2 °C overshoot without software knowing whether the **physical heat path is intact** (gap collapse, sleeve slip, heater delamination).

---

## The Breakdown Scenario

Step-by-step cause-and-effect narrative if the design is built as-is without closing the identified gaps.

### Phase 1 — Thermal cycle 1, hour 0 → hour 6 (48 h crystallization run)

```
[Heater ON] → sleeve expands (α_metal > α_glass)
     ↓
Radial gap at glass–sleeve interface opens slightly on one side
     ↓
Woven fiber compresses on the opposite side (asymmetric contact)
     ↓
Heat flux skews: more energy into bottom-growth zone on one azimuth,
less on the seam side (3–5 mm radial gap in sleeve + 5 mm heater gap)
     ↓
Pt100 at vial bottom reads T_process_C = 40.0 °C (setpoint met)
     ↓
Actual T at imaged ROI is 40.8 °C on one side, 39.1 °C on the other
     ↓
Nucleation rate shifts; PAT sees morphology change unrelated to chemistry
```

### Phase 2 — Hour 12, robot re-grasps vial or arm vibrates cradle on 8020

```
PETG cradle (T_g ~ 80 °C) is in "cool zone" but conducts heat from
bakelite neck collar via conduction path
     ↓
Micro-yield in PETG mounting features + heater film creep under M4 stack
     ↓
Vial Z shifts 0.3–0.8 mm (requirement: < 0.5 mm)
     ↓
Camera ROI drifts > 1 px; sleeve slot edge enters FOV if oriented poorly
     ↓
Software still logs valid T_process_C — no fault flag
     ↓
ML pipeline trains on misregistered crystal images at "correct" temperature
```

### Phase 3 — Hour 24, solvent vapor + thermal cycling

```
Headspace solvent condenses on cooler upper vial / insulator neck
     ↓
Bakelite shroud surface contamination changes emissivity
     ↓
Optional: PI heater adhesive (bench alternate) debonds at seam
     ↓
Air gap between heater and sleeve → runaway local heating at remaining contact patch
     ↓
Hardware OT relay trips OR worst case: localized sleeve hot spot
     ↓
Run abort with no granular diagnostic ("overtemp" — root cause unknown)
```

**Note:** The design documents already rate several requirements as **Partial** (uniformity, overshoot, vial position after cycling). The gap is not awareness — it is the lack of a **deterministic failure-detection loop** between those partials and software state.

---

## Structural mental model

Force and heat balance sketch of the radial stack:

```
        Bakelite shroud (5 mm wall)
              ↓ clamps via M4 (4 corners)
    ┌─────────────────────────────┐
    │  Flex heater (1 mm, creeps) │
    ├─────────────────────────────┤
    │  Metal sleeve (1 mm wall)     │── radial seam gap (3 mm arc)
    │    ║ 1.25 mm radial gap ║   │
    │    ║ woven fiber sheet  ║   │
    │    ║   Glass vial       ║   │  ← only Z support: 2 mm collar on base
    └─────────────────────────────┘
              ↑
    Bakelite base (Z registration, sleeve lock)
              ↑
    PETG cradle on 8020  ← NOT in heated band, but flexes under arm loads
```

### Moment-arm concern

If this module mounts on a robot-accessible station, any lateral load during vial exchange applies torque at the **neck collar** (15 mm tall, 1 mm relax gap to insulator OD). That is a **cantilever on glass**, not a kinematic seat. The glass bottom is the imaging window and must stay clear, so a full bottom clamp cannot be added without blocking PAT (process analytical technology / bottom-view imaging).

---

## Domain assessment

| Domain | Assessment |
|--------|------------|
| **Fabricability** | **Yes** — off-the-shelf flex heaters, CNC bakelite, thin metal sleeve, conventional PID. Not over-engineered. |
| **Thermal physics** | **Conditionally viable** for heat-up and hold if Pt100 is in liquid and uniformity requirements are relaxed for early prototype. |
| **SDL integration risk** | **High** until mechanical registration and heat-path integrity are instrumented — software can report success while physics drifts. |
| **Gaps in current docs** | Good self-awareness (Partial ratings, bench checklist). Weak on **closed-loop verification** and **expansion/gap mechanics**. |

---

## The Cross-Examination

Three targeted questions for the Architect / designer to answer before fabrication release.

### 1. Gap budget under thermal expansion

With sleeve ID = 27.254 + 2.5 mm and aluminum/steel sleeve at ΔT = 35 °C (25 → 60 °C), compute the diametral change of sleeve ID vs. glass OD.

- Does the woven fiber sheet maintain **≥ X N/mm circumferential contact pressure** at all azimuths, or does the vial effectively **float** inside the sleeve after heat-up?
- What is the measured contact resistance (°C·cm²/W) at the glass–sleeve interface **before and after 10 thermal cycles**?

### 2. M4 clamp torque spec and heater integrity

- What is the **maximum allowable screw torque** on the 1 mm flex heater film (PI vs. silicone) before pad delamination or resistance trace fracture?
- How is clamp integrity verified in software — e.g., **heater resistance drift monitoring**, **multi-point T validation** (bottom Pt100 vs. secondary RTD on sleeve vs. IR spot check)?
- Or is `T_process_C` the sole ground truth?

### 3. 48-hour registration contract

The bench checklist requires ROI drift < 1 px over 10 min imaging and vial shift < 0.5 mm after thermal cycling. The mechanical stack has **intentional radial clearance**, a **radial seam gap**, and **PETG + bakelite** thermal expansion paths.

- What is the **kinematic datum chain** from 8020 extrusion → camera → vial bottom that survives 48 h continuous operation **without** re-homing?
- What **physical sensor** (not vision) detects when that chain has broken?

---

## Alignment with design-document partial requirements

The following items are already rated **Partial** in `flex_heater_analysis.tex`. This audit treats them as **release blockers** until bench proof exists:

| Requirement | Design status | Auditor concern |
|-------------|---------------|-----------------|
| Heated wall contact depth (≥ 10 mm into liquid zone) | Partial | Confirm sleeve/heater height in CAD; verify with thermocouple mapping |
| Liquid thermal uniformity (no external stirring) | Partial | Natural convection + side heating → azimuthal gradients at seam |
| Process temperature at imaged bottom growth zone | Partial | Pt100 in liquid required; sleeve metal alone is insufficient |
| Programmable ramp rate (0.1–5 °C/min) | Partial | Heat-up OK; no active cool-down below ambient |
| Hold stability and step overshoot | Partial | Low thermal mass → fast tracking but overshoot risk |
| Vial position after thermal cycling (< 0.5 mm shift) | Partial | Sleeve seam clamp + glass–metal expansion untested |

---

## Recommended response from designer

When responding to this audit, please address:

1. Calculations or measurements for **thermal expansion vs. radial gap budget**
2. **Torque spec** and heater pad mechanical limits (PI and silicone variants)
3. Proposed **software/hardware fault detection** beyond single-point Pt100
4. **Datum chain** and registration monitoring for 48 h runs
5. Any design revisions planned before CNC / heater PO release

---

*End of audit.*
