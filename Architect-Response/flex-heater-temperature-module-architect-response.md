# Flex Heater Temperature Module — Architect Response to SDL Design Audit

**Role:** SDL Architect / Lead Hardware Engineer  
**In response to:** `Audit/flex-heater-temperature-module-audit.md`  
**Design references:**
- `flex_heater_analysis.tex`
- `Temperature-Module_Flexheater_v1/references/temperature_module_design.tex`
- `Temperature-Module_Flexheater_v1/Temperature-Module_Flexheater_v1.py`

**Date:** 2025-06-23  
**Status:** Pre-fabrication architect response — for design team / fabrication release review

---

## Executive summary

The audit is **accurate and fair**. The flex-heater stack is a **valid Phase-0 thermal prototype** — fabricable, not over-engineered, and conditionally viable for heat-up and hold with Pt100 in the liquid.

The central concern is also correct:

> **The control loop closes on liquid temperature; the SDL loop must close on heat-path integrity and mechanical registration — and those are not in software yet.**

The design documents show good self-awareness (Partial ratings, bench checklist). What is missing is the **deterministic bridge** from those partials to fault flags the ML pipeline can trust.

**Recommendation:** Proceed with prototype fabrication for thermal bench validation. **Do not** adopt this stack as SDL-primary until bench proof and minimum fault-detection instrumentation are in place.

---

## Mental model: three loosely coupled subsystems

The control stack currently treats three subsystems as one. They are not.

```
                    ┌─────────────────────────────────┐
   HEAT PLANT       │  SSR → flex film → sleeve → glass → liquid  │
   (side-heated,    │  Low mass, azimuthal asymmetry, seam gaps    │
    low inertia)    └─────────────────────────────────┘
                              ↓ only measured here
                    ┌─────────────────────────────────┐
   CONTROL LOOP     │  Pt100 in liquid → PID → T_process_C log   │
                    └─────────────────────────────────┘
                              ≠
                    ┌─────────────────────────────────┐
   MECH / PAT       │  8020 → PETG → bakelite → glass bottom → ROI │
   (kinematic chain)│  Radial float + neck cantilever + creep     │
                    └─────────────────────────────────┘
```

| Assessment | Verdict |
|------------|---------|
| **Right** | Side-wall heating preserves bottom-view PAT. Off-the-shelf heater + CNC bakelite + PID is fabricable and appropriately scoped for an early prototype. |
| **Wrong (for SDL closure)** | Assuming `T_process_C == setpoint` means the experiment is valid. The audit's Phase 1–3 breakdown narrative is physically plausible with the current stack. |

---

## Audit pressure points — architect verdict

| Audit claim | Assessment |
|-------------|------------|
| **1.25 mm radial float + woven fiber only** | **Valid.** Sleeve ID = glass OD + 2.5 mm diametral → **1.25 mm radial clearance per side** (`SLEEVE_ID_EXTRA_DIAMETRAL_MM = 2.5`). No circumferential preload. Fiber improves thermal contact; it does **not** kinematically constrain the vial. |
| **M4 through 1 mm film → creep / hot spots** | **Valid for prototype.** Four corner pads concentrate load on PI/silicone that softens at 40–60 °C. Washers help; they do not eliminate asymmetric creep over 48 h. |
| **Single-point liquid T, no heat-path integrity check** | **Valid and is the #1 SDL blocker.** Docs specify Pt100 + safety hardware (E-stop, OT relay) but **no** heater resistance drift monitoring, secondary temperature validation, or registration fault channel. |

---

## Response to cross-examination questions

### 1. Gap budget under thermal expansion

**Geometry (from CAD):**

```
Glass OD:          D_g = 27.254 mm
Sleeve ID:         D_s = 27.254 + 2.5 = 29.754 mm
Initial radial gap: g₀ = (D_s − D_g) / 2 = 1.25 mm
```

**ΔT = 35 °C (25 → 60 °C), linear expansion:**

| Material | α (µm/m·°C) | ΔD on relevant diameter |
|----------|-------------|-------------------------|
| Borosilicate glass | ~3.3 | ΔD_g ≈ 3.3×10⁻⁶ × 27.254 × 35 ≈ **0.003 mm** |
| Aluminum sleeve | ~23 | ΔD_s ≈ 23×10⁻⁶ × 29.754 × 35 ≈ **0.024 mm** |
| Steel 304 sleeve | ~17 | ΔD_s ≈ **0.018 mm** |

**Net effect on heat-up:** Metal expands faster than glass → **gap widens** by roughly **0.008–0.010 mm radial** (it does not close). After heat-up the vial **floats more**, not less.

```
  COLD                         HOT (60 °C)
  ┌──────────┐                 ┌──────────┐
  │  sleeve  │                 │  sleeve  │  ← ID grew ~0.02 mm diametral
  │ ║ 1.25mm ║                 │ ║ ~1.26mm║
  │ ║  gap   ║                 │ ║  gap   ║
  │ ║ glass  ║                 │ ║ glass  ║  ← OD grew ~0.003 mm
  └──────────┘                 └──────────┘
       fiber                      fiber compresses on ONE side only
```

**Contact pressure:** With no radial clamp, circumferential pressure is **not specifiable** — it is gravity + assembly hand-fit + asymmetric fiber compression. Bench must measure contact resistance (e.g. thin foil thermocouple or IR map) **before and after 10 thermal cycles**. Until then, assume the vial **floats** azimuthally after heat-up.

**Design implication:** 2.5 mm diametral clearance is reasonable for **assembly**; it is **not** a registration or uniformity strategy. Tighten only after bench data, not before CNC lock.

---

### 2. M4 clamp torque and software ground truth

**Torque (pre-PO — vendor-specific, order of magnitude):**

| Variant | Practical max (flat washer under head) | Failure mode |
|---------|----------------------------------------|--------------|
| **PI / Kapton** | **0.25–0.35 N·m** hand-tight + 1/8 turn | Pad delamination, trace fracture at hole |
| **Silicone** | **0.15–0.25 N·m** | Film cold-flow, uneven sleeve contact |

**Procedure:** Torque wrench on M4, star pattern, **witness marks** on screw head + bakelite; re-check after first 40 °C hold.

**Software today:** `T_process_C` from liquid Pt100 is the **control** ground truth, not the **experiment validity** ground truth.

**Minimum fault-detection layer before SDL runs (no custom parts):**

1. **Heater resistance at cold** — log R at 20 °C at startup; flag if |ΔR/R| > ~2% (delamination / trace damage).
2. **Secondary T sanity** — sleeve-mounted K-type or second Pt100 on sleeve OD: expect bounded offset from liquid T during hold; flag if offset diverges (air gap / heater lift-off).
3. **Duty-cycle anomaly** — at stable hold, mean SSR duty should sit in a learned band; runaway duty at constant setpoint → heat-path fault.
4. **Vision registration** (promote bench checklist to runtime gate) — ROI centroid drift > N px → `FAULT_REGISTRATION`, pause experiment.

Single-point Pt100 alone is **insufficient** for closed-loop SDL integrity.

---

### 3. 48-hour registration contract

**Datum chain (as designed):**

```
8020 extrusion (station frame)
    → PETG cradle (printed, T_g ~ 80 °C — cool zone but not zero creep)
        → Bakelite base disk (CNC, sleeve lock + vial Z seat)
            → 2 mm glass neck collar (Z only, 1 mm wall)
                → Glass bottom @ Z=0 (PAT window, no bottom clamp)
    Camera ← fixed to station, NOT to module
```

**Neck collar:** 15 mm tall, ID = side insulator OD + **1 mm diametral relax** — clearance fit, not a kinematic seat. Lateral load from robot re-grasp → **moment on glass** at the collar, not at the imaging bottom.

**Physical sensor for broken chain:** **None in current design.** The only check is indirect (10 min ROI drift < 1 px in the bench checklist).

**Honest 48 h contract:**

| Requirement | Current design can promise? |
|-------------|----------------------------|
| < 0.5 mm vial shift after thermal cycling | **Unproven** — Partial rating is correct |
| ROI stable 48 h without re-homing | **Unproven** — depends on PETG + screw creep |
| Detect break without operator | **No** — needs software fault flags above |

For 48 h crystallization, plan either **periodic vision re-registration** (acceptable for early SDL) or **mechanical revision** before trusting unattended ML labels.

---

## Moment-arm concern (robot station)

If the module is robot-accessible, lateral load during vial exchange applies torque at the **neck collar** — a **cantilever on glass**, not a kinematic seat. The glass bottom is the imaging window and must stay clear; a full bottom clamp cannot be added without blocking PAT.

Mitigations for robot exchange:

- Approach/grasp from +Z only; minimize lateral shove into collar.
- Consider cradle features in bakelite or aluminum at sleeve lock interfaces (not PETG) for load-bearing contacts.

---

## Alignment with design-document partial requirements

The following are correctly rated **Partial** in `flex_heater_analysis.tex`. Treat as **SDL adoption blockers** until bench proof exists:

| Requirement | Design status | Architect stance |
|-------------|---------------|------------------|
| Heated wall contact depth (≥ 10 mm into liquid zone) | Partial | Confirm in CAD; verify with thermocouple mapping |
| Liquid thermal uniformity (no external stirring) | Partial | Side heating + seam → azimuthal gradients expected |
| Process temperature at imaged bottom growth zone | Partial | Pt100 in liquid required — correct approach |
| Programmable ramp rate (0.1–5 °C/min) | Partial | Heat-up OK; no active cool-down below ambient |
| Hold stability and step overshoot | Partial | Low thermal mass → tune PID; expect overshoot risk |
| Vial position after thermal cycling (< 0.5 mm shift) | Partial | Sleeve seam + expansion + creep untested |

**Safety hardware** (E-stop, OT relay, fused SSR path) is **Met** — protects catastrophic failure, not silent scientific failure.

---

## Pre-fabrication release stance

### Proceed

- CNC bakelite (base + side insulator)
- Metal sleeve fabrication
- Flex heater PO (PI and silicone variants)
- Thermal bench per `flex_heater_analysis.tex` §Bench-test checklist

### Block SDL-primary adoption until

1. Bench checklist passes **two consecutive days** (existing design bar).
2. **10 thermal cycles** with contact mapping + vial shift measurement (dial indicator on rim vs. base datum).
3. Software logs **heater R + secondary sleeve T + registration fault** alongside `T_process_C`.

### Design revisions to consider before locking CNC / heater PO

Smallest impact first:

| Priority | Change | Rationale |
|----------|--------|-----------|
| **A** | Reduce `SLEEVE_ID_EXTRA_DIAMETRAL_MM` from 2.5 → **1.0–1.5** after one vial fit trial | Less radial float; fiber still compliant |
| **B** | **Split clamp strategy:** M4 on bakelite–sleeve–heater OD stack only; avoid crushing film over inner glass bore | Locks sleeve without loading heater pad onto gap region |
| **C** | **3-point tangential pad** on sleeve ID (PTFE or fiber) instead of full annular loose gap | Azimuthal centering without blocking bottom view |
| **D** | Replace PETG cradle load interfaces with **bakelite or aluminum** at sleeve lock | Less micro-yield under arm loads |

**Do not** add bottom clamp — PAT constraint is non-negotiable.

---

## Recommended next artifacts

1. **Datum chain + fault matrix** (one page): what sensor/log proves what; fault codes for SDL orchestration.
2. **CAD constant trial:** tighter sleeve gap (`SLEEVE_ID_EXTRA_DIAMETRAL_MM` 1.0–1.5) with physical vial fit check.
3. **Bench protocol:** audit Phase 1 scenario — expansion, 10 cycles, azimuthal T map, ROI drift under hold.

---

## Conclusion

The audit correctly identifies the primary SDL risk: **software can report thermal success while the physical heat path and vial registration drift.** The flex-heater module remains the right architecture for bottom-view crystallization PAT. Close the gap with bench proof and minimum instrumentation before fabrication spend is treated as SDL release spend.

---

*End of architect response.*
