# Flex Heater Temperature Module — Architect Response (Round 2)

**Role:** SDL Architect / Lead Hardware Engineer  
**In response to:** `Audit/flex-heater-temperature-module-audit-followup.md`  
**Companion artifact:** `Architect-Response/datum-chain-and-fault-matrix.md`  
**Date:** 2025-06-23  
**Status:** Conditional fabrication release accepted — SDL-primary gates specified

---

## Executive summary

The auditor follow-up is **correct on all three residual pressure points.** Round 1 described intent; round 2 **specifies** thresholds, procedure, and honest registration limits.

| Auditor finding | Architect action |
|-----------------|------------------|
| Fault detection proposed, not designed | **`datum-chain-and-fault-matrix.md`** — fault codes, thresholds, wiring, log schema |
| Sleeve T does not fully validate glass–liquid path | Acknowledged; HP rules + FMEA row; glass OD tape TC during commissioning |
| CNC may lock wrong gap | **Gap trial before production CNC**; first units **PROTOTYPE ONLY** at 2.5 mm |
| Phase 3 (condensation / debond) not addressed | Added to fault matrix §5; adhesive alternate restricted |
| Vision registration during nucleation | **Explicit contract:** pre-run lock; no continuous claim through dense nucleation |

**Fabrication:** Accept auditor **conditional release**. Prototype sleeve + single bakelite set at 2.5 mm labelled prototype; freeze gap after fit trial before batch CNC.

**SDL-primary:** Blocked until fault matrix is **implemented in software** and bench calibration closes §6 open items.

---

## Acceptance of auditor verdict

The follow-up correctly states round 1 was **good enough for prototype spend, not for SDL-primary trust.** No dispute.

The three-subsystem mental model **will be added** to `flex_heater_analysis.tex` in a future doc revision (heat plant / control loop / mech-PAT).

---

## Round-2 cross-examination answers

### 1. Sleeve T vs. liquid T — what offset is a fault?

Full specification is in `datum-chain-and-fault-matrix.md` §3.2–3.3. Summary:

**Expected ΔT_sl = T_sleeve_C − T_liquid_C at 40 °C hold, 10 mL water (healthy stack, commissioning values):**

| Statistic | Value |
|-----------|-------|
| Mean ΔT_sl | **+1.5 to +4.0 °C** |
| Max azimuth spread on sleeve OD (bench map) | **±2.0 °C** |

**Fault assertion (`FAULT_HEAT_PATH`) — ANY of:**

| Rule | Threshold |
|------|-----------|
| HP-1 | ΔT_sl > **+6.0 °C** for **≥ 120 s** in hold window |
| HP-2 | ΔT_sl < **+0.5 °C** for **≥ 120 s** at setpoint ≥ 35 °C |
| HP-3** | \|d(ΔT_sl)/dt\| > **2.0 °C/min** for **≥ 60 s** during hold |
| HP-4 | `ssr_duty` > **0.85** for **≥ 300 s** AND \|T_liquid − setpoint\| > **1.0 °C** |

Hold window = \|T_liquid − setpoint\| < 1.0 °C for ≥ 300 s.

After bench calibration, tighten HP-1/HP-2 to ±2σ of measured ΔT_sl (minimum span 3 °C).

**FMEA — air gap at glass–sleeve interface:**

| Predicted signal | Value |
|------------------|-------|
| T_sleeve_C | 43–48 °C |
| T_liquid_C | 38.5–40.0 °C |
| ΔT_sl | **+4 to +8 °C** |
| ssr_duty | > 0.75 sustained |
| **Caught?** | **Yes** via HP-1 and/or HP-4 |

**Auditor concern (sleeve OD ≠ glass–liquid path):** Valid. Sleeve-only monitoring is **necessary but not sufficient.** Mitigations:

1. HP-2 catches detached sleeve sensor (false “good” offset).
2. HP-4 catches liquid lag under max duty.
3. **Commissioning only:** K-type tape on **glass OD** at imaged height — one 40 °C hold map — to correlate glass wall T vs. ΔT_sl and tighten thresholds.
4. Long-term: revision **C** (tangential ID pads) improves glass–sleeve contact repeatability.

---

### 2. Gap trial before metal spend — procedure

Revision A cannot wait until after production CNC. Procedure:

#### Step 0 — Drawing discipline (immediate)

- All CAD exports for first fabrication batch: title block note **`SLEEVE_ID_EXTRA_DIAMETRAL_MM = 2.5 — PROTOTYPE ONLY`**.
- **Quantity 1** bakelite base + side insulator for gap learning. Batch CNC waits for sign-off.

#### Step 1 — Adjustable sleeve prototypes (before production metal)

**Preferred:** Laser/waterjet **flat pattern** → roll to cylinder → **hose clamp or seam screw** (not production M4 stack). Build **three IDs**:

| Trial | Diametral extra (mm) | Radial gap/side (mm) |
|-------|----------------------|----------------------|
| T1 | 1.0 | 0.50 |
| T2 | 1.5 | 0.75 |
| T3 | 2.5 (current CAD) | 1.25 |

Material: 0.5–1.0 mm **304 SS** or aluminum sheet (same as production).

#### Step 2 — Insert / fit go-no-go (room temp, 5 vials from CSV spread)

| Criterion | Go | No-go |
|-----------|-----|-------|
| **Axial insert** | Vial slides in under **< 5 N** hand force (≈ 0.5 kg push) without jam | Binding, chip risk, or > 10 N |
| **Radial lash** | Dial indicator on rim: **< 0.3 mm** peak-to-peak at mid-body | > 0.5 mm |
| **Fiber install** | Woven sheet wraps bore; no buckling on insert | Fiber tears or stacks unevenly |
| **Post-heat lash** (one cycle 25→40→25 °C) | Δlash **< 0.2 mm** | > 0.4 mm |

**Select** smallest gap that passes all **Go** rows → recommended freeze value.

#### Step 3 — Thermal spot check (winner only)

- 40 °C hold, 10 mL water; azimuthal **4-point** sleeve / glass wall map.
- Reject gap if top–bottom liquid ΔT > 0.5 °C or azimuth spread > 2 °C at liquid wall (tape TC).

#### Step 4 — Sign-off

| Role | Action |
|------|--------|
| Mechanical lead | Fit sheet signed |
| Architect | Freeze `SLEEVE_ID_EXTRA_DIAMETRAL_MM` in `Temperature-Module_Flexheater_v1.py` + CSV note |
| Auditor (optional) | Review before batch CNC PO |

**Production sleeve CNC** runs only after Step 4. First bakelite at 2.5 mm is learning stock, not production datum.

---

### 3. Vision registration — ROI not empty

**Honest contract (no waiver):**

| Period | Registration guarantee |
|--------|------------------------|
| **Pre-run** (empty vial) | ROI locked; centroid stored |
| **Heat-up / early hold** (empty or clear liquid) | Monitored — `FAULT_REGISTRATION` if drift > **1.5 px** × 3 frames |
| **Dense nucleation** | **Not monitored** — `registration_status = UNMONITORED` |
| **Between-run / post-run** | Re-check; flag `REGISTRATION_SUSPECT` if drift > 2 px |

**Mechanical drift vs. morphology:** During nucleation, software **does not** infer mechanical drift from crystal appearance. Options:

1. **Pre-run empty reference only** for absolute frame (default Phase-0).
2. **Low-coverage segmentation** (< 20% ROI crystals): mask crystals, phase-correlate background glass texture (threshold 2.0 px).
3. **48 h uninterrupted registration:** **Not claimed.** Phase-0 SDL contract = **pre-run lock + post-run validation + re-homing between runs** when arm exchange or chemistry change occurs.

This matches the auditor’s request to state explicitly and drop the 48 h uninterrupted claim.

---

## Response to residual breakdown scenario

Auditor cascade if team stops after bench thermal pass:

| Risk | Mitigation in round 2 |
|------|----------------------|
| Bench pass interpreted as SDL-ready | Fault matrix + ML ingest rejection rule (§4) |
| Fault layer never built | **SDL-primary gate #3** — implementation required |
| ROI drifts during nucleation undetected | `UNMONITORED` status; post-run suspect flag; no ML ingest on suspect |
| Training on wrong boundary conditions | `fault_flags` + `registration_status` in every log sample |

---

## Release conditions — architect acceptance

### Approved now (aligned with auditor)

- Flex heater PO (PI + silicone)
- **Prototype** sleeve (sheet-metal trials T1–T3)
- Bakelite CNC **qty 1**, **PROTOTYPE ONLY** at 2.5 mm
- Thermal bench per existing checklist
- `datum-chain-and-fault-matrix.md` (this round)

### Required before SDL-primary (architect agrees — no waiver)

1. Bench checklist — two consecutive days  
2. 10 thermal cycles — contact map + dial-indicator vial shift  
3. Fault detection **implemented** with logged fields: `heater_R_ohm`, `T_sleeve_C`, `T_liquid_C`, `ssr_duty`, `fault_flags`  
4. **Frozen** `SLEEVE_ID_EXTRA_DIAMETRAL_MM` after §2 sign-off  
5. Datum chain + fault matrix in repo ✓ (calibration §6 still open)

### Recommended before second CNC batch (architect agrees)

- Revision **B** (split clamp) in CAD before scaling qty  
- Revision **D** (PETG → bakelite/aluminum load interfaces) if robot exchange in Phase-1 SDL  

---

## Deliverables map

| Auditor request | Document |
|-----------------|----------|
| Fault matrix, thresholds, wiring, log schema | `datum-chain-and-fault-matrix.md` |
| Round-2 cross-examination answers | This file |
| Gap trial procedure | This file §2 + fault matrix §6 |
| Three-subsystem model in design docs | Pending edit to `flex_heater_analysis.tex` |

---

## Conclusion

Auditor conditional release is **accepted.** Prototype fabrication may proceed under **PROTOTYPE ONLY** gap labelling and sheet-metal sleeve trials before production CNC.

SDL-primary and ML ingest remain **blocked** until software implements the fault matrix and bench calibration closes open thresholds.

---

*End of architect response (round 2).*
