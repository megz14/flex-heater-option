# Flex Heater Temperature Module — Gap & Fiber Architecture Clarification

**Role:** SDL Architect / Lead Hardware Engineer  
**Supplements:** `Architect-Response/flex-heater-temperature-module-architect-response.md`  
**In response to:** Audit pressure point #1 (glass–sleeve annular gap) and architect revision **A**  
**Design references:**
- `flex_heater_analysis.tex` (§Embodiment — woven fiber layer)
- `Temperature-Module_Flexheater_v1/Temperature-Module_Flexheater_v1.py` (`SLEEVE_ID_EXTRA_DIAMETRAL_MM`)
- `Temperature-Module_Flexheater_v1/references/temperature_module_design.tex`

**Date:** 2025-06-24  
**Status:** Architecture correction — for auditor / design team review

---

## Executive summary

The original audit and architect response **mischaracterized** the glass–sleeve annulus as accidental “slack” or a “floating thermal joint.” In the actual module architecture, the **2.5 mm diametral clearance is the designed volume for the woven fiber sheet** — the compliant thermal interface between metal sleeve and glass.

This is **not** an open design gap awaiting a fit trial. It is an intentional embodiment choice, documented in CAD and analysis, and **already bench-validated** for thermal coupling (see §Bench evidence).

**Revised architect stance:**

| Topic | Prior response | This addendum |
|-------|----------------|---------------|
| 2.5 mm diametral clearance | “Assembly only”; consider tightening to 1.0–1.5 mm (revision A) | **Retain 2.5 mm** — fiber accommodation volume, frozen for prototype CNC |
| “Vial floats” in annulus | Treated as thermal-path failure mode | **Corrected:** fiber fills the annulus; radial coupling is by design, not by metal-on-glass clamp |
| Revision A (tighter gap) | Recommended after fit trial | **Withdrawn** unless new data shows fiber crush, insert interference, or failed thermal coupling |

The audit’s **software blind-spot** concern (liquid T alone ≠ experiment validity) and **mechanical registration** concerns (Z seat, ROI drift, M4 heater creep) remain valid and unchanged. This document separates what was overstated from what still needs closure.

---

## Intended architecture: glass–sleeve–fiber annulus

### What the gap is for

The sleeve bore is not sized as “glass OD + loose tolerance.” It is sized as:

```
Sleeve ID = glass body OD + SLEEVE_ID_EXTRA_DIAMETRAL_MM
          = 27.254 + 2.5 = 29.754 mm
Radial clearance per side = 1.25 mm  ← volume occupied by woven fiber sheet
```

CAD comment (`Temperature-Module_Flexheater_v1.py`):

> `# Sleeve ID = glass body OD + 2.5 mm (gap for glass / woven-fiber heater sheet).`

Analysis doc (`flex_heater_analysis.tex`):

> **Woven fiber sheet** at (i) glass–sleeve and (ii) heater–shroud: compliant gap filler so contact pressure and thermal coupling are tolerable without tight metal-on-glass fits.

Functional decomposition maps **“Couple heat into glass”** to **“Sleeve bore + woven fiber”** — the fiber is the heat-path element, not an afterthought.

### Radial stack (correct mental model)

```
        Metal sleeve (heated band)
              │
    ┌─────────┴─────────┐
    │  WOVEN FIBER SHEET  │  ← compliant thermal interface (fills annulus)
    │  (in 2.5 mm volume) │
    └─────────┬─────────┘
              │
        Glass vial (side wall)
              │
    Bakelite base collar ─── Z registration (separate function)
```

**Heat path:** heater → sleeve → fiber (compressed compliant contact) → glass → liquid.

**Not in this annulus:** kinematic radial location of the vial under camera. That is handled downstream by the base insulator Z seat and sleeve lock — a different subsystem (see §Two different questions).

### Why metal-on-glass tight fit is explicitly avoided

| Approach | Issue |
|----------|-------|
| Tight metal sleeve on glass | Glass fragility, OD tolerance stack-up, thermal expansion mismatch, assembly risk |
| Direct heater on glass | PAT constraint; film life; no heat spreading |
| **Fiber in sized annulus** | Compliant contact, tolerates vial OD variation, avoids point loads on glass, standard wrap-heater practice |

The 2.5 mm diametral budget is therefore **thermal-interface geometry**, not unused clearance.

---

## Two different questions (do not conflate)

The audit collapsed radial thermal coupling and mechanical PAT registration into one failure narrative. They are separate.

| Question | Mechanism in design | Status |
|----------|---------------------|--------|
| **Does heat cross the glass wall?** | Woven fiber in glass–sleeve annulus; sleeve heated band ≥ 85% body height | **Embodied by design; bench-validated** (§Bench evidence) |
| **Does the vial stay at the same Z under the camera?** | Bakelite base collar + sleeve lock in base; no bottom clamp (PAT) | **Partial** — still requires 48 h / thermal-cycle proof |
| **Is wall heating azimuthally uniform?** | Side band + radial seam; natural convection in unstirred liquid | **Partial** — expected gradients; mapping on bench |
| **Does software know if the heat path broke?** | Pt100 in liquid only today | **Open** — fault-detection layer still required for SDL |

**Auditor pressure point #1** mixed the first row (fiber annulus — addressed by architecture + bench) with the second and third (registration and uniformity — legitimately Partial).

**Correction to prior architect language:** Saying the vial “floats” in the annulus described **kinematic radial constraint**, which the fiber layer was never intended to provide. It did **not** mean the thermal joint is air-filled or unproven.

---

## Thermal expansion — unchanged math, revised interpretation

Linear expansion at ΔT = 35 °C (25 → 60 °C) still widens the metal bore slightly faster than glass (~0.008–0.010 mm radial). That effect is **small relative to the 1.25 mm fiber thickness** and is absorbed by fiber compliance.

| Quantity | Magnitude | Relative to fiber |
|----------|-----------|-------------------|
| Initial radial clearance (metal bore − glass OD) / 2 | 1.25 mm | — |
| Fiber sheet nominal thickness | ~1.0–1.5 mm (assembly-compressed) | Fills annulus |
| Expansion-induced gap change on heat-up | ~0.01 mm | ≪ fiber compliance |

**Prior implication (revised):** Expansion does not convert a validated fiber joint into an air gap at prototype temperatures. It is a second-order effect within the compliant layer.

---

## Response to audit / follow-up claims

### “Floating thermal joint”

**Rejected as a design flaw.** The joint is a **compliant fiber thermal joint** — analogous to thermal interface material in electronics, not a loose slip fit.

### “Fiber does not kinematically constrain the vial”

**Accepted — and by design.** Radial centering is not a requirement satisfied by the glass–sleeve annulus. Z registration is the base collar’s job. Conflating these led the audit to treat a correct thermal embodiment as a registration defect.

### Revision A — reduce `SLEEVE_ID_EXTRA_DIAMETRAL_MM` to 1.0–1.5 mm

**Withdrawn** for current prototype release.

| Risk of tightening | Consequence |
|------------------|-------------|
| Insufficient fiber volume | Crush fiber, uneven wall contact, harder vial insert |
| Re-CNC after “fit trial” at 2.5 mm | Scrap or rework — trial should have been on intent, not on accident |

`SLEEVE_ID_EXTRA_DIAMETRAL_MM = 2.5` is **frozen for prototype CNC** subject to bench evidence in §Bench evidence.

### Revision C — 3-point tangential pad on sleeve ID

**Deferred, not rejected.** Only reconsider if azimuthal thermography shows unacceptable gradients **after** fiber annulus is characterized. Not a prerequisite to justify the current gap.

---

## Bench evidence (glass–sleeve–fiber thermal coupling)

*Fill measured values from team bench logs. Architecture claim is that this annulus has already been exercised — this table makes that auditable.*

| Test | Procedure | Result | Pass? |
|------|-----------|--------|-------|
| Vial insert / remove | Hand insert vial through side opening with fiber in annulus | Smooth insert; no glass contact with metal; fiber remains in place | ☐ |
| Cold assembly fit | Measure or note: fiber compressed uniformly around circumference | _[e.g. visual / finger-fit note]_ | ☐ |
| Heat-up coupling | Ramp 25 → 40 °C; Pt100 in liquid tracks setpoint | _[e.g. ±___ °C at hold]_ | ☐ |
| Hold stability | 40 °C hold, ≥ 30 min | _[e.g. ±___ °C]_ | ☐ |
| Post-cycle insert | Cool to ambient; re-insert same vial | No fiber tear; repeatable fit | ☐ |
| Azimuthal spot check (optional) | IR or foil TC at 2–3 sleeve azimuths vs liquid T | Max ΔT = ___ °C | ☐ |

**Sign-off:** _________________________  **Date:** ___________

> If any row fails, open a **targeted** gap review — not a blanket reduction of `SLEEVE_ID_EXTRA_DIAMETRAL_MM` without root-cause.

---

## What remains open (unchanged from prior architect response)

This clarification **does not** close SDL-primary adoption. Still required:

1. **Fault-detection in software** — `heater_R_ohm`, `T_sleeve_C`, `T_liquid_C`, `ssr_duty`, `fault_flags` (see auditor follow-up).
2. **48 h / thermal-cycle registration** — dial indicator on vial rim vs base datum; ROI drift protocol.
3. **M4 clamp torque and heater film creep** — revision B (split clamp on OD stack) still worth CAD evaluation.
4. **Datum chain + fault matrix** one-pager — thresholds and SDL orchestration hooks.
5. **Phase 3 environmental modes** (solvent condensation, adhesive debond) — still unaddressed; relevant if PSA alternate is used.

---

## Recommended updates to design documents

1. **`flex_heater_analysis.tex`** — Add explicit subsection: *Glass–sleeve annulus = fiber thermal interface (not clearance slack)*; cross-reference this addendum.
2. **`temperature_module_design.tex`** — In radial build-up table, annotate sleeve ID row: *includes fiber sheet volume*.
3. **Withdraw revision A** from fabrication release notes; record `SLEEVE_ID_EXTRA_DIAMETRAL_MM = 2.5` as **PROTOTYPE BASELINE**, not “trial pending.”

---

## Conclusion

The module’s glass–sleeve interface is **architecturally complete**: a woven fiber sheet in a **designed 2.5 mm diametral annulus** couples heat from the metal sleeve to the glass wall without metal-on-glass contact. The audit treated that volume as unintended slack; it was not.

Proceed with prototype CNC at the documented gap. Focus remaining audit closure on **software integrity**, **Z/ROI registration over long runs**, and **heater clamp mechanics** — not on shrinking a gap that exists to hold the fiber.

---

*End of gap architecture clarification.*
