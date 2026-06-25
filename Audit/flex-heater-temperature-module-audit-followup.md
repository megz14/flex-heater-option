# Flex Heater Temperature Module — Auditor Follow-Up (Post-Architect Response)

**Auditor role:** SDL Reliability / Pre-Fabrication Review  
**In response to:** `Architect-Response/flex-heater-temperature-module-architect-response.md`  
**Original audit:** `Audit/flex-heater-temperature-module-audit.md`  
**Date:** 2025-06-23  
**Status:** Conditional fabrication release — open items remain

---

## Auditor verdict on architect response

**Overall:** The architect response is **substantive, honest, and materially advances the design conversation.** It concedes the audit's central claim, supplies quantitative expansion math, proposes a minimum fault-detection layer, and draws a defensible line between **Phase-0 thermal prototype** and **SDL-primary adoption**.

**Fabrication release stance (auditor):** **Approved for prototype build** (bakelite, sleeve, heater PO, thermal bench) **with conditions** listed in §Release conditions below. **Not approved** for unattended 48 h SDL runs or ML label trust until open items are closed.

---

## What the architect answered satisfactorily

| Audit item | Architect response | Auditor assessment |
|------------|-------------------|-------------------|
| Radial float / no kinematic constraint | Confirmed 1.25 mm/side; fiber ≠ constraint | **Closed** — no dispute |
| Expansion widens gap on heat-up | Quantified ~0.008–0.010 mm radial (Al/steel vs. glass) | **Closed** for linear free expansion; see residual gap below |
| M4 creep / hot spots | Conceded; torque bands 0.15–0.35 N·m by variant | **Partially closed** — order-of-magnitude only |
| Single-point Pt100 as sole validity check | Conceded #1 SDL blocker | **Closed** as diagnosis |
| Datum chain | Documented 8020 → PETG → bakelite → collar → glass | **Closed** as documentation |
| No physical registration sensor | Admitted; vision drift as runtime gate | **Closed** as honesty; **not closed** as mitigation |
| Proceed vs. block SDL-primary | Prototype yes; SDL-primary blocked until bench + instrumentation | **Aligned** with auditor intent |

The **three-subsystem mental model** (heat plant / control loop / mech-PAT) is the right abstraction and should be added to `flex_heater_analysis.tex` so future readers do not collapse them again.

---

## The Pressure Points (remaining after architect response)

1. **Fault detection is proposed, not designed.** Heater R at cold, secondary sleeve T, duty-cycle anomaly, and vision `FAULT_REGISTRATION` are sensible — but there are **no thresholds, wiring diagrams, log schema, or SDL orchestration hooks** in the design repo. Until those exist, the architect has described a **test plan intent**, not a **closed-loop system**.

2. **Secondary temperature on sleeve OD does not validate the glass–liquid path.** A sleeve-mounted K-type proves the **outer metal band** is warm. It does **not** prove heat crossed the 1.25 mm glass–sleeve gap and reached the imaged bottom zone. An air gap at the glass wall can leave sleeve hot and ROI cold — the proposed offset check may **false-pass**.

3. **Fabrication may lock in the wrong gap before the fit trial.** Priority revision **A** (reduce `SLEEVE_ID_EXTRA_DIAMETRAL_MM` to 1.0–1.5) is correctly deferred until a physical vial fit check — but the release stance still authorizes CNC at **2.5 mm today**. If bakelite and sleeve are machined at 2.5 mm, revision A becomes a **re-CNC or scrap event**, not a constant tweak.

---

## The Breakdown Scenario (what still fails if we stop here)

**Architect agrees Phase 1–3 is plausible. This is the residual cascade if prototype fab proceeds without closing open items:**

```
Prototype CNC locked at 2.5 mm diametral gap
     ↓
Bench thermal tests PASS (Pt100 in liquid, ±1 °C at 40 °C hold)
     ↓
Team interprets "bench checklist pass" as SDL-ready
     ↓
Fault-detection layer never implemented (no wiring, no log fields)
     ↓
48 h run: azimuthal gradient + slow collar creep
     ↓
T_process_C stable; ROI drifts 2–4 px; crystals nucleate off-center
     ↓
Vision gate absent → run completes
     ↓
Training set: correct chemistry label, wrong spatial + thermal boundary conditions
```

**Phase 3 (solvent condensation / heater debond) from the original audit was not addressed in the architect response.** That failure mode remains **open** — especially if the adhesive-only alternate is used on the bench.

---

## Cross-examination of the architect response (round 2)

Three questions the architect must still answer before SDL-primary unlock:

### 1. Sleeve T vs. liquid T — what offset is a fault?

The architect proposes a bounded offset between sleeve and liquid T during hold. **Specify the numbers:**

- At 40 °C hold, 10 mL water, what is the **expected** sleeve OD − liquid ΔT (mean and max azimuth)?
- At what |ΔT| or |d(ΔT)/dt| does software assert `FAULT_HEAT_PATH`?
- Show one **FMEA row**: air gap at glass–sleeve interface → predicted sleeve T, liquid T, and whether the proposed check catches it.

### 2. Gap trial before metal spend — what is the actual procedure?

Revision A defers tighter gap until after fit trial, but CNC is authorized now.

- Will the **first** sleeve be **sheet-metal prototype** (laser/waterjet, adjustable) before bakelite final machining?
- What is the **go/no-go** insert force spec for vial into sleeve at 1.0, 1.25, 1.5, 2.5 mm radial gap?
- Who signs off that `SLEEVE_ID_EXTRA_DIAMETRAL_MM` is frozen for production CNC?

### 3. Vision registration fault — what happens when the ROI is not empty?

`FAULT_REGISTRATION` on ROI centroid drift > N px assumes a **stable empty-field reference** or **segmentable crystals**.

- During nucleation, when crystals occupy the ROI, how does registration distinguish **mechanical drift** from **morphology change**?
- Is periodic re-homing against the **empty vial bottom feature** (pre-run only) the actual contract? If so, state that explicitly and drop the claim of 48 h uninterrupted registration.

---

## Release conditions (auditor)

### Approved now

- Flex heater PO (PI + silicone variants)
- Metal sleeve **prototype** fabrication (prefer adjust-and-learn before production qty)
- Bakelite CNC **if** drawing revision records current 2.5 mm gap as **PROTOTYPE ONLY**
- Thermal bench per existing checklist
- Architect's three recommended artifacts (fault matrix, gap trial, Phase 1 bench protocol)

### Required before SDL-primary adoption (no waiver)

1. Bench checklist — **two consecutive days** (existing bar)
2. **10 thermal cycles** — contact map + dial-indicator vial shift (architect bar)
3. **Fault-detection implemented in software** with logged fields: `heater_R_ohm`, `T_sleeve_C`, `T_liquid_C`, `ssr_duty`, `fault_flags`
4. **Frozen** `SLEEVE_ID_EXTRA_DIAMETRAL_MM` after physical fit sign-off
5. **Datum chain + fault matrix** one-pager in repo (architect artifact #1)

### Recommended before second CNC batch (auditor add)

- Evaluate revision **B** (split clamp — M4 on OD stack only) in CAD before scaling quantity
- Replace PETG load interfaces per revision **D** if robot exchange is in scope for Phase-1 SDL

---

## Auditor scorecard: cross-examination round 1

| Question | Answered? | Quality |
|----------|-----------|---------|
| 1. Gap budget / expansion | **Yes** | Strong — quantitative; contact pressure honestly "not specifiable" |
| 2. M4 torque + software ground truth | **Partial** | Torque OOM; fault layer sketched, not specified |
| 3. 48 h registration + physical sensor | **Partial** | Datum chain yes; physical sensor = no; vision fallback qualified |

---

## Conclusion

The architect did not hand-wave the audit. The response is **good enough to justify prototype spend** and **not good enough to justify SDL-primary trust**. Treat the fault-detection bullet list and revision table as **release gates**, not footnotes.

**Next document expected from architect:** `datum-chain-and-fault-matrix.md` (or equivalent) with thresholds, fault codes, and wiring — before any run whose data will feed the ML pipeline.

---

*End of auditor follow-up.*
