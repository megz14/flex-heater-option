# Datum Chain & Fault Matrix — Flex Heater Temperature Module

**Module:** SDL Module C — Flex Heater Temperature Module  
**Status:** Draft for SDL-primary gate (implement before ML-training runs)  
**Related:** `Audit/flex-heater-temperature-module-audit-followup.md`  
**Date:** 2025-06-23

---

## 1. Datum chain (spatial)

### 1.1 Primary chain (PAT / imaging)

```
[Station] 8020 frame (welded / bolted, assumed stable over 48 h)
    │
    ├─► [Camera mount] rigid bracket → camera optical axis (+Z view)
    │
    └─► [Module cradle] PETG on 8020 (load path — weak link under arm exchange)
            │
            └─► [Base_Insulator] bakelite disk (CNC datum A: top face Z = −2 mm)
                    ├─► Sleeve lock features (datum B: sleeve OD radial position)
                    ├─► Vial Z seat: 2 mm neck collar on glass OD (datum C: vial Z)
                    └─► Centre bore: glass bottom @ Z = 0 (datum D: PAT plane)
```

### 1.2 What each datum controls

| Datum | Physical feature | Controls | Stability risk |
|-------|------------------|----------|----------------|
| **A** | Bakelite base top face | Sleeve Z, module height on cradle | Low (CNC) |
| **B** | Sleeve lock in base | Sleeve azimuth / radial vs. cradle | Medium (seam clamp, PETG flex) |
| **C** | 2 mm vial neck collar | Vial Z vs. base | Medium (glass tolerance, creep) |
| **D** | Glass bottom @ Z = 0 | Camera focus plane, ROI | High (radial float, collar cantilever) |
| **—** | Camera ↔ 8020 | ROI in image space | Low if camera bracket is metal |

### 1.3 Registration contract (explicit)

| Claim | Supported? | Notes |
|-------|------------|-------|
| 48 h uninterrupted mechanical registration without intervention | **No** | Not claimed |
| Pre-run empty-vial ROI lock before each experiment | **Yes** | Required |
| Run-time drift detection when ROI is empty or background-dominant | **Yes** | See §3.4 |
| Run-time drift detection during dense nucleation | **No** | Morphology dominates; defer to between-run checks |
| Re-homing allowed between runs on same vial | **Yes** | Expected for Phase-0 SDL |

---

## 2. Instrumentation & wiring (minimum fault layer)

### 2.1 Sensor list

| Tag | Sensor | Location | Interface | Sample rate |
|-----|--------|----------|-----------|-------------|
| `T_liquid_C` | Pt100 (4-wire) | In liquid, ≤ 5 mm above vial bottom, centred | PID controller / SDL ADC | ≥ 1 Hz |
| `T_sleeve_C` | K-type (sheathed, Ø1 mm) | Sleeve OD, mid-height, **seam-opposite azimuth** (+Y), between heater and insulator | SDL ADC (cold-junction compensated) | ≥ 1 Hz |
| `heater_R_ohm` | Derived | Flex heater element | 4-wire or R = V/I at known low power pulse at startup | Once per run + optional hourly |
| `ssr_duty` | Derived | SSR control line | Software PWM duty 0–1 | ≥ 1 Hz |
| `heater_state` | Digital | SSR enable | GPIO | ≥ 1 Hz |

**Wiring sketch (conceptual):**

```
Mains ──[Fuse]──[E-STOP NC]──[OT relay NC]──[SSR]── Flex heater
                      │
PID ──────────────────┘ (SSR control)

Pt100 ── 4-wire ── PID (control) + SDL log tap
K-type ─────────── SDL ADC (monitor only — not PID input)
```

### 2.2 Heater resistance check (`heater_R_ohm`)

At **cold start** (T_module < 30 °C), before full-power heat:

1. Apply **5% rated heater voltage** for 2 s (or vendor-specified sense current).
2. Measure V, I → `heater_R_ohm`.
3. Compare to baseline `R_0` recorded at commissioning.

| Condition | Fault code |
|-----------|------------|
| \|R − R_0\| / R_0 > **2%** | `FAULT_HEATER_R` |
| Open circuit | `FAULT_HEATER_OPEN` |
| R < 0.5 × R_0 | `FAULT_HEATER_SHORT` |

---

## 3. Fault matrix

### 3.1 Fault codes

| Code | Severity | Meaning | SDL action |
|------|----------|---------|------------|
| `FAULT_HEATER_R` | Abort | Heater resistance drift vs. baseline | Cut heat, log, block run |
| `FAULT_HEATER_OPEN` | Abort | Open heater element | Cut heat, block run |
| `FAULT_HEAT_PATH` | Abort | Sleeve–liquid thermal inconsistency | Cut heat, log, block ML ingest |
| `FAULT_OVERTEMP` | Abort | Hardware OT relay or T > T_max | Hardware + software cut |
| `FAULT_REGISTRATION` | Pause / abort | ROI mechanical drift vs. pre-run | Pause imaging + heat hold; operator alert |
| `FAULT_DUTY_ANOMALY` | Warn → abort | SSR duty out of learned band at hold | Warn 60 s, then abort |
| `FAULT_ESTOP` | Abort | E-stop active | Hardware cut |

### 3.2 `FAULT_HEAT_PATH` — thresholds (round-2 specification)

**Definitions:**

- `ΔT_sl = T_sleeve_C − T_liquid_C` (sleeve OD minus liquid Pt100)
- **Hold window:** \|T_liquid_C − setpoint\| < 1.0 °C for ≥ 300 s

**Expected healthy band (to be calibrated on bench, 10 mL water):**

| Setpoint | Expected ΔT_sl (mean) | Expected ΔT_sl (max azimuth, bench map) |
|----------|----------------------|----------------------------------------|
| 25 °C | +0.5 to +2.0 °C | ±1.5 °C sleeve azimuth spread |
| 40 °C | **+1.5 to +4.0 °C** | ±2.0 °C sleeve azimuth spread |
| 60 °C | +2.0 to +5.0 °C | ±2.5 °C sleeve azimuth spread |

*Sleeve OD is expected **above** liquid T because the sensor sits on the heated metal path outside the glass thermal resistance.*

**Assert `FAULT_HEAT_PATH` if ANY:**

| Rule | Condition | Rationale |
|------|-----------|-----------|
| **HP-1** | ΔT_sl > **+6.0 °C** for **≥ 120 s** in hold window | Sleeve runaway / air gap on heater–sleeve |
| **HP-2** | ΔT_sl < **+0.5 °C** for **≥ 120 s** in hold window at setpoint ≥ 35 °C | Sleeve sensor detached or liquid sensor wrong; gap falsely looks OK |
| **HP-3** | \|d(ΔT_sl)/dt\| > **2.0 °C/min** for **≥ 60 s** during hold | Sudden delamination / contact loss |
| **HP-4** | `ssr_duty` > **0.85** for **≥ 300 s** AND \|T_liquid_C − setpoint\| > **1.0 °C** | PID maxing out; heat not reaching liquid |

**Calibration gate:** After first bench pass, tighten HP-1/HP-2 to ±2σ of measured ΔT_sl at 40 °C hold (minimum span 3 °C).

### 3.3 FMEA row — air gap at glass–sleeve interface

| Field | Value |
|-------|-------|
| **Failure mode** | Air gap (~120° arc) between glass OD and sleeve ID; woven fiber compressed on opposite side |
| **Cause** | Excess radial clearance + asymmetric expansion + vial float |
| **Local effect** | Azimuthal heat flux; wall nucleation biased |
| **T_sleeve_C** (OD, seam-opposite) | 43–48 °C (elevated; PID drives harder) |
| **T_liquid_C** (bottom Pt100) | 38.5–40.0 °C (may still reach setpoint slowly) |
| **ΔT_sl** | **+4 to +8 °C** |
| **ssr_duty** | > 0.75 sustained |
| **Caught by HP-1 / HP-4?** | **Yes** (if ΔT_sl > 6 °C or duty high with liquid lag) |
| **False-pass risk** | **Partial** — small gap with ΔT_sl < 6 °C may pass; mitigated by **azimuthal bench map** during commissioning and HP-4 |
| **Residual mitigation** | Commissioning thermocouple **tape to glass OD** (one run only) to correlate ΔT_glass vs. ΔT_sl; optional Phase-1.5 |

### 3.4 `FAULT_REGISTRATION` — vision gate

**Pre-run (required, empty vial, thermal equilibrium optional):**

1. Capture `ROI_ref` template (bottom glass texture + fixed annulus).
2. Store centroid `(cx_0, cy_0)` and reference phase-correlation peak `ρ_0`.

**During run:**

| Phase | Method | Threshold |
|-------|--------|-----------|
| **Empty / pre-nucleation** | Phase correlation vs. `ROI_ref` | \|Δcentroid\| > **1.5 px** for **3 consecutive frames** → `FAULT_REGISTRATION` |
| **Low crystal coverage** (< 20% ROI area by segmentation) | Same + mask crystals | \|Δcentroid\| > **2.0 px** |
| **Dense nucleation** | **Disable** centroid gate | Log `registration_status = UNMONITORED` |
| **Post-run** | Re-check empty or cleared ROI | Drift > 2 px → flag run `REGISTRATION_SUSPECT` for ML ingest |

**48 h contract:** Pre-run lock + between-segment checks only. **No claim** of continuous registration through dense nucleation.

### 3.5 `FAULT_DUTY_ANOMALY`

After commissioning, record `duty_mean` and `duty_σ` at 40 °C hold (10 mL water, healthy stack).

| Condition | Action |
|-----------|--------|
| \|ssr_duty − duty_mean\| > **3σ** for 180 s at hold | `WARN_DUTY` |
| Same for 300 s | `FAULT_DUTY_ANOMALY` |

---

## 4. Log schema (SDL ingest minimum)

Per sample (≥ 1 Hz):

```json
{
  "t_utc": "ISO-8601",
  "T_liquid_C": 40.02,
  "T_sleeve_C": 43.1,
  "T_setpoint_C": 40.0,
  "delta_T_sl_C": 3.08,
  "heater_R_ohm": 48.2,
  "ssr_duty": 0.42,
  "heater_state": true,
  "control_mode": "hold",
  "fault_flags": [],
  "registration_status": "LOCKED | MONITORED | UNMONITORED | FAULT",
  "roi_drift_px": 0.3
}
```

**ML ingest rule:** Reject run if any sample has `FAULT_*` (except cleared `WARN_*`) or `registration_status = FAULT`, or `REGISTRATION_SUSPECT` on post-run check.

---

## 5. Phase 3 failure — solvent condensation / heater debond (added)

| Failure mode | Detection | Mitigation |
|--------------|-----------|------------|
| Solvent condenses on upper vial / insulator | Visual inspection; optional humidity / dew point log | Orient sleeve slot away from camera; hood exhaust; matte bakelite |
| PSA heater debond (adhesive alternate) | **HP-1 + HP-4** within minutes; local hot spot may trip OT | **Production: screw clamp only.** Adhesive for bench trials ≤ 2 h attended |
| Bakelite emissivity change (contamination) | Indirect — duty creep over days | Wipe protocol between chemistries; separate module per solvent class if needed |

---

## 6. Open items (bench must close)

| Item | Owner | Done when |
|------|-------|-----------|
| Calibrate ΔT_sl bands at 25 / 40 / 60 °C | Thermal bench | Values replace §3.2 expected bands |
| Record `duty_mean`, `duty_σ` at 40 °C hold | Thermal bench | §3.5 populated |
| Commission `R_0` per heater SKU | Electrical | §2.2 baseline stored |
| Glass OD tape TC correlation (1 run) | Thermal bench | FMEA false-pass risk reduced or HP thresholds tightened |
| Gap trial sign-off → freeze `SLEEVE_ID_EXTRA_DIAMETRAL_MM` | Mechanical | See round-2 response §2 |

---

*End of datum chain & fault matrix.*
