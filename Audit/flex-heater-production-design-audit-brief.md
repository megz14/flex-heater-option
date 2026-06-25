# Flex Heater Temperature Module — Production Design Audit Brief

**Auditor role:** SDL Reliability / **Production-Ready Hardware Review**  
**Supersedes emphasis (not replaces):** Rounds 1–2 fault-matrix work — still required for SDL-primary, but **secondary** to embodiment selection  
**Design references:**
- `flex_heater_analysis.tex`
- `Temperature-Module_Flexheater_v1/references/temperature_module_design.tex`
- `Temperature-Module_Flexheater_v1/Temperature-Module_Flexheater_v1.py`
- `Flex heater designs/Flex heater designs.py`

**Date:** 2025-06-24  
**Status:** Auditor mandate update — for Architect / design team / fabrication PO review

---

## Executive summary

Prior audit rounds correctly stress-tested **software integrity**, **registration**, and **open-wrap seam failure modes**. They under-weighted the question that matters for a **production crystallization module**:

> **Which physical embodiment gives robust, repeatable center-field nucleation and circumferential uniformity at researcher-affordable cost?**

This brief **reframes the auditor** from prototype-paranoia alone toward **production-ready thermal geometry**. The team plans to order **two module variants** on one fabrication cycle. The auditor should treat that as a **designed A/B experiment**, not scope creep — and should **weigh incremental PO cost** against the cost of shipping the wrong geometry to SDL.

**Recommendation:** Audit and bench both variants in parallel. **Freeze one SKU** for SDL-primary after A/B metrics — do not instrument around a seam defect on a geometry that may not be the production pick.

---

## Auditor mandate (revised)

### Primary lens — production crystallization physics

| Ask | Why |
|-----|-----|
| Does the wrap geometry put the **PAT ROI center** in the preferred nucleation zone? | Bottom-view SDL trains on center-field morphology |
| Is circumferential heating **symmetric** enough without stirring? | Side-wall modules lack oil-bath stirring |
| Is assembly **repeatable** for 48 h unattended runs? | DFA, cartridge insert, torque witness |
| Does lead wire routing avoid **cold spots and glare** at the bottom ROI? | Tab placement is a thermal + optical design choice |
| After A/B, is there **one frozen production SKU**? | Two variants are for learning, not permanent dual inventory |

### Secondary lens — SDL integrity (rounds 1–2, still required)

Fault matrix, registration contract, and ML ingest rules remain **gates for SDL-primary** — but they should be evaluated on the **winning variant**, not used to delay embodiment decisions on Variant B.

### Explicitly deprioritize (until open-wrap wins A/B)

| Low ROI if closed-wrap is production candidate | Reason |
|------------------------------------------------|--------|
| Seam-opposite K-type as primary azimuth story | Closed-wrap has no seam cold zone |
| Extended T1/T2/T3 gap trials as main release blocker | Gap is fiber volume; variant comparison resolves uniformity |
| Azimuthal FMEA written only for open-wrap seam | Self-inflicted asymmetry; fix geometry first |

---

## Two SKU strategy — Variant A vs Variant B

### Variant A — Open wrap (current CAD baseline)

**Embodiment:** Radial seam gaps on metal sleeve, flex heater, and side insulator; vial insert via **side opening**.

| Constant (current) | Value | Role |
|--------------------|-------|------|
| `METAL_SLEEVE_GAP_WIDTH_MM` | 3.0 mm | Sleeve seam arc |
| `FLEX_HEATER_GAP_WIDTH_MM` | 5.0 mm | Heater seam; M4 hole layout datum |
| `INSULATOR_GAP_WIDTH_MM` | 10.0 mm | Insulator seam + assembly access |
| Lead tab (flat pattern) | Mid-height, left edge (Design 1 or 2) | Wire exit at seam side |

**Purpose in A/B:** Assembly-friendly fallback; documents whether side insert is needed for robot/human workflow.

**Known liabilities (auditor):**

- Seam azimuth **cold zone** → edge-biased nucleation risk  
- Single `T_sleeve_C` at seam-opposite may **miss** gradient on opposite arc  
- Side opening may enter **camera FOV** if mis-oriented  

**When Variant A wins:** Side insert is mandatory (robot cannot top-load); open-wrap bench beats closed-wrap on center nucleation despite seam.

---

### Variant B — Closed wrap (production candidate)

**Embodiment:** **No radial opening** in metal sleeve, flex heater, or side insulator — full 360° band (minus bottom PAT clearance). Vial loads from **top** into a pre-built **cartridge** (sleeve + heater + insulator on bakelite base). Glass bottom remains at Z = 0 for imaging.

| Change from Variant A | Rationale |
|-----------------------|-----------|
| `METAL_SLEEVE_GAP_WIDTH_MM` → **0** (no seam cut) | Eliminate seam cold zone |
| `FLEX_HEATER_GAP_WIDTH_MM` → **0** (continuous wrap) | Uniform circumferential heat flux |
| `INSULATOR_GAP_WIDTH_MM` → **0** (continuous wrap) | Symmetric insulation |
| Lead solder tab → **top of band**, away from camera | Top-fed wall heat; wire clear of bottom ROI |
| Vial insert → **axial drop-in** from top | Cartridge assembled once; vial swapped per run |

**Thermal / crystallization intent:**

```
        [Lead tab + wire exit @ TOP of heated band]
                    ↓
        Upper sleeve wall heats first (heat enters high)
                    ↓
        Conduction + natural convection in unstirred liquid
                    ↓
        Wall region warmer; bottom CENTRE (PAT ROI) cooler
                    ↓
        Nucleation favors centre of imaged disk — not glass wall edge
                    ↓
        Crystal growth proceeds bottom → up (desired SDL morphology)
```

**Auditor physics check (not blocking — bench proves):**

- Horizontal plane: ROI **centre** is farthest from heated wall → tends **cooler** than near-wall liquid at same depth  
- Vertical: top-fed band can establish **top-warm / bottom-cooler** stratification if band height and power are tuned  
- **Claim is empirical** — A/B bench must map liquid T at centre-bottom vs near-wall vs top headspace  

**Assembly liabilities (auditor must review):**

- Cartridge build order: fiber in annulus → sleeve → heater wrap → insulator → clamp  
- Top insert: vial must not catch fiber; Z seat on base collar still registers bottom  
- Heater continuous wrap: unfold width = **π × sleeve OD** (no gap subtraction) — verify JLCPCB max panel width  
- M4 clamp pattern may need **redesign** for closed wrap (no seam-aligned corners; evenly spaced tangential pads)  

**When Variant B wins:** Center nucleation score, azimuthal uniformity, and PAT ROI stability beat Variant A at ≤ incremental cost budget (§Cost).

---

## Lead tab placement — Variant B specification

Current flat patterns (`Flex heater designs.py`, Designs 1–3) place the solder tab **mid-height on the left edge** (seam side). For **Variant B only**, specify:

| Parameter | Variant A | Variant B (required) |
|-----------|-----------|----------------------|
| Tab azimuth | Seam side (−Y region) | **Top centre** or top quadrant **opposite camera** |
| Tab height | Mid-band (≈ 37 mm from base) | **Top edge** of heater pattern (≈ 75% body height line) |
| Wire route | Down seam to controller | **Up/away** from vial; avoid crossing bottom FOV |
| Design ID | Existing Design 1 or 2 | **New Design 4** — closed wrap, top tab, M4 pads per revised layout |

**Auditor check:** DXF review confirms tab is not in the bottom 25% of band (keep electrical heat leak and stiff wire away from PAT plane).

---

## Cost framework (research group budget)

The auditor **must** score recommendations on **incremental spend**, not theoretical perfection.

### Estimated incremental cost — Variant B vs A-only order

| Line item | Variant A only | + Variant B incremental | Notes |
|-----------|----------------|---------------------------|-------|
| Flex heater PCB/film (JLCPCB) | 1 flat pattern | **+1 pattern** same order | Shared panel; second artwork only |
| Metal sleeve | 1–3 prototype qty | **+same qty** second sleeve profile | No seam cut may be **simpler** CNC |
| Side insulator (bakelite) | Qty 1 prototype | **+0** if outer OD unchanged | Same wrap OD; only seam cut differs |
| Base insulator | Qty 1 | **+0** | Shared |
| Engineering / CAD | Baseline | **+1–2 days** closed-wrap + Design 4 | Main human cost |
| Bench time | Baseline checklist | **+1 day** A/B comparison | Same instruments |

**Auditor rule:** Do **not** recommend a third fabrication path (e.g. T1/T2/T3 gap matrix **and** two full wrap variants **and** extended fault-injection) without a **written budget cap**. Prefer:

```
One PO  →  Variant A + Variant B heaters/sleeves  →  A/B bench  →  freeze one SKU
```

over:

```
Multiple gap trials  →  open-wrap only  →  seam instrumentation  →  maybe revisit closed-wrap
```

### Cost-triggered auditor decisions

| If incremental Variant B cost is… | Auditor stance |
|-----------------------------------|----------------|
| **< 20%** of module hardware PO | **Require** Variant B on same order |
| **20–40%** | **Strongly recommend**; waiver needs PI sign-off |
| **> 40%** | Require **written value proposition** (which single metric Variant B must beat) |

---

## Production-ready audit checklist

Use this **before** SDL-primary unlock on either variant.

### Geometry & DFA

- [ ] Variant B CAD: seam gap constants = 0 on sleeve, heater, insulator  
- [ ] Design 4 flat pattern: top tab, closed wrap, panel width within vendor limit  
- [ ] Cartridge assembly SOP: fiber install, torque witness, vial top insert force  
- [ ] Bottom PAT path clear — no metal under vial; no tab/wire in FOV  
- [ ] Sleeve lock in base: azimuth defined for closed wrap (no seam key — use pin or asymmetric pocket)  

### Crystallization performance (A/B gates)

- [ ] Azimuthal liquid-wall map at 40 °C hold (≥ 4 azimuths) — **pass:** spread ≤ spec  
- [ ] Centre-bottom vs near-wall liquid ΔT — **pass:** centre cooler or equal (Variant B target)  
- [ ] Nucleation site distribution in ROI (≥ 3 repeats per variant) — **pass:** ≥ 70% first crystals in centre 60% of ROI diameter  
- [ ] Top-to-bottom growth direction (video or time-lapse) — **pass:** predominantly upward from bottom face  
- [ ] Hold stability ± spec with Pt100 at bottom centre  

### Robustness (winning variant only)

- [ ] 10 thermal cycles — vial shift < 0.5 mm  
- [ ] Fault matrix implemented in firmware (round 2 bar)  
- [ ] Two consecutive bench days — existing checklist  

### Production freeze

- [ ] One `SLEEVE_ID_EXTRA_DIAMETRAL_MM` value (fiber annulus — see gap clarification doc)  
- [ ] One wrap variant (A or B) frozen in `Temperature-Module_Flexheater_v1.py`  
- [ ] Losing variant archived — not dual-maintained in SDL orchestration  

---

## A/B bench protocol

**Goal:** Decide production SKU on **crystallization relevance**, not seam fault codes alone.

### Setup (both variants)

- Same vial lot, same fill volume (e.g. 10 mL water or standard crystallization cocktail)  
- Same Pt100 position (≤ 5 mm above bottom, centred)  
- Same ramp/hold (e.g. 25 → 40 °C at 0.5 °C/min, hold 2 h)  
- Same camera ROI (bottom centre disk)  

### Measurements

| # | Measurement | Method | Variant B expected advantage |
|---|-------------|--------|------------------------------|
| M1 | Azimuthal wall ΔT | Tape TC or IR at 4 azimuths, mid-height | Lower spread (no seam) |
| M2 | Centre vs wall liquid ΔT | Two TCs or IR map at bottom plane | Centre ≤ wall (cooler core) |
| M3 | Nucleation count in ROI zones | Image analysis: centre disk vs annulus | More centre hits |
| M4 | Time to first crystal in ROI centre | Video timestamp | Earlier or equal centre nucleation |
| M5 | Growth direction | Time-lapse morphology | Bottom-up dominance |
| M6 | Registration drift | Pre/post ROI centroid | Comparable or better |

### Scoring (simple)

| Metric | Weight | Winner |
|--------|--------|--------|
| M1 azimuth spread | 25% | Lower spread |
| M3 centre nucleation fraction | 35% | Higher centre fraction |
| M5 bottom-up growth | 25% | Qualitative win |
| M6 drift + assembly time | 15% | Lower drift / faster insert |

**Production pick:** Variant with higher weighted score **and** assembly acceptable for SDL workflow (robot top-load vs side insert).

**Auditor:** Block SDL-primary on **losing** variant. Do not require closed-wrap fault matrix on open-wrap if B wins.

---

## Cross-examination for architect (production round)

1. **Is side opening used in the actual SDL vial exchange workflow?** If no → justify Variant A on order.  
2. **Provide Design 4 DXF** — closed wrap, top tab, revised M4 layout.  
3. **Cartridge SOP** — how is vial inserted without fiber damage? Insert force spec?  
4. **Closed-wrap unfold width** — confirm within JLCPCB panel; state quote for **two** patterns on one order.  
5. **Azimuth datum without seam** — what keys sleeve rotation in base insulator?  
6. **After A/B, which SKU is frozen?** Date and sign-off role.  

---

## Relationship to prior audit documents

| Document | Status after this brief |
|----------|-------------------------|
| `flex-heater-temperature-module-audit.md` | Valid for open-wrap risks; **do not treat seam issues as production destiny** |
| `flex-heater-temperature-module-audit-followup.md` | Gap trial deprioritized if fiber annulus validated; **variant A/B supersedes T1/T2/T3 as primary path** |
| `flex-heater-temperature-module-audit-round2-verdict.md` | Fault matrix still required on **winning** variant |
| `flex-heater-gap-architecture-clarification.md` | **Compatible** — fiber annulus unchanged; closed-wrap does not shrink gap |
| `datum-chain-and-fault-matrix.md` | Update sensor placement note if Variant B wins (no seam-opposite; use +Y or averaged map at commissioning) |

---

## Auditor verdict template (post A/B)

```
Variant A (open wrap):   [ PASS / FAIL ] production — score __/100
Variant B (closed wrap): [ PASS / FAIL ] production — score __/100

Production SKU frozen:   [ A / B ]  on ________
Incremental PO cost:     ________  (within budget cap: Y/N)

SDL-primary blocked until:
  [ ] Winning variant bench checklist (2 days)
  [ ] Fault matrix in firmware
  [ ] Nucleation A/B metrics documented
```

---

## Conclusion

A production-focused auditor does **not** ignore failure modes — it **chooses geometry** that removes them before writing fault codes. Closed-wrap with top lead tab is a coherent production hypothesis: **symmetric wall heat**, **cooler centre**, **bottom-up growth**, **one extra heater pattern on the same PO**.

Audit **both** variants. Pick **one**. Instrument the winner.

---

*End of production design audit brief.*
