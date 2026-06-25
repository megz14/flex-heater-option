# Metal Sleeve — Design Summary & JLC Sheet-Metal Manufacturability

**Project:** SDL Module C — Flex Heater Option  
**Document status:** Engineering note (prototype release)  
**CAD authority:** `Temperature-Module_Flexheater_v1/Temperature-Module_Flexheater_v1.py`  
**Related:** [flex-heater-gap-architecture-clarification.md](flex-heater-gap-architecture-clarification.md), [flex-heater-temperature-module-architect-response-round2.md](flex-heater-temperature-module-architect-response-round2.md)

---

## 1. Purpose

This note captures the **metal sleeve** as we designed it in CAD and early architecture discussions, and evaluates whether it can be fabricated through **JLC sheet-metal services** (laser/waterjet cutting + forming). It separates what is **straightforward for JLC**, what depends on **rolling rather than press-brake bending**, and what pushes us toward **prototype sheet metal first, production CNC later**.

**Scope clarification:** JLCPCB manufactures the **flex heater film** (flat PCB/flex pattern). The **metal sleeve** is a separate mechanical part, typically ordered through **JLC CNC / JLCCNC sheet-metal fabrication** (or equivalent laser-cut + roll/form shop). This document addresses the sleeve only.

---

## 2. Design intent (from our CAD sessions)

The sleeve is a **thin cylindrical band** around the glass vial body. It is the heated metal path between the flex heater and the woven-fiber thermal interface.

### 2.1 Functional role

| Function | How the sleeve delivers it |
|----------|----------------------------|
| Heat conduction | 1 mm radial wall carries heat from the flex heater OD into the bore |
| Fiber annulus | Sleeve ID is **oversized on purpose** — not clearance slack, but volume for woven fiber |
| Bottom imaging | Open bottom; no metal under the vial base (PAT camera path) |
| Heater clamping | M3 clearance holes align with the flex heater and insulator stack |
| Wrap assembly | Radial **seam gap** on world **−Y** models where a flat blank closes around the vial |

The 2.5 mm diametral gap is architecturally frozen as **PROTOTYPE ONLY** until T1–T3 fit trials sign off (see §6).

### 2.2 Key dimensions (default vial: body OD 27.254 mm)

| Parameter | Formula / constant | Value |
|-----------|-------------------|-------|
| Sleeve ID | `od_glass_body + SLEEVE_ID_EXTRA_DIAMETRAL_MM` | **29.754 mm** |
| Wall thickness | `SLEEVE_WALL_THICKNESS_RADIAL_MM` | **1.0 mm** radial |
| Sleeve OD | ID + 2 × wall | **31.754 mm** |
| Heated band height | 85% of body height (no neck) | **50.63 mm** (Z = 0 → +Z) |
| Below-XY extension | 10% of body height | **5.96 mm** (−Z from Z = 0) |
| Total axial span | 85% + 10% of body | **56.58 mm** |
| Radial seam gap | `METAL_SLEEVE_GAP_WIDTH_MM` at mid-wall, centred on −Y | **5.0 mm** arc |
| Material (intent) | Aluminum or **304 stainless** sheet | 0.5–1.0 mm for trials; **1.0 mm** in CAD |

Constants live at the top of `Temperature-Module_Flexheater_v1.py`:

```python
SLEEVE_ID_EXTRA_DIAMETRAL_MM = 2.5
SLEEVE_WALL_THICKNESS_RADIAL_MM = 1.0
SLEEVE_HEIGHT_BODY_FRACTION = 0.85
SLEEVE_BOTTOM_BODY_FRACTION_EXT = 0.10
METAL_SLEEVE_GAP_WIDTH_MM = 5.0
```

### 2.3 CAD feature stack (`Metal_Sleeve` component)

| Step | Feature | Description |
|------|---------|-------------|
| 03 | `Metal_Sleeve_Section` | Annulus on XY plane |
| 04 | `Metal_Sleeve_Extrude` | +Z to 85% body height |
| 05 | `Metal_Sleeve_Bottom_Extension` | −Z extension (10% body) |
| 06 | M3 clamp holes (×4) | Clearance through sleeve wall; **no M3 thread cut in sleeve** |
| 07 | `Metal_Sleeve_Gap_Cut` | Circumferential seam opening, annular arc (not straight chord) |

**Evolution from early chat:** The sleeve began as a plain cylinder (ID = glass OD + 2.5 mm, 1 mm wall). We then added 85% height, aluminum/steel appearance, a **bottom extension**, a **5 mm seam gap** (matching the wrap concept used on the flex heater), and **four M3 through-holes** positioned from the **unfolded rectangle** corner layout (replacing an earlier M4 / 10×10 mm relief concept).

### 2.4 Thermal stack context

```
Flex heater (Kapton, JLCPCB) → metal sleeve OD → fiber in 2.5 mm annulus → glass wall → liquid
```

The sleeve bore is sized for **fiber compression**, not metal-on-glass contact. Any sheet-metal prototype must preserve ID within the fit-trial budget (§6).

---

## 3. Flat pattern — how the 3D sleeve maps to sheet metal

The sleeve is mentally (and physically) a **rectangular blank** rolled into a cylinder with a deliberate gap at the seam.

### 3.1 Unfolded blank (computed from CAD constants)

| Blank dimension | Estimate | Notes |
|-----------------|----------|-------|
| **Width (circumferential)** | **≈ 88.6–91.0 mm** | π × sleeve ID − seam gap (inner-arc method ≈ 88.64 mm; neutral-axis estimate ≈ 90.99 mm) |
| **Height (axial)** | **56.58 mm** | Full sleeve span including below-XY extension |
| **Thickness** | **1.0 mm** | Single-gauge sheet |
| **Seam gap** | **5.0 mm** | Left as open gap or closed with clamp/screw in assembly — not welded shut in prototype |

For comparison, the flex heater flat pattern on the same module is ≈ **92 mm × 44.7 mm** (JLCPCB order) — the sleeve blank is the same order of size and easily fits on a standard sheet panel.

### 3.2 Forming operation — rolling, not box bending

Although this falls under JLC’s **sheet-metal** service, the primary forming step for this geometry is **rolling** (curving a flat strip into a cylinder), not **press-brake flange bending** (90° bends on enclosures).

JLC’s published process list includes laser/waterjet cutting, **press brake bending**, **rolling**, and joining (rivet/weld/fastener). This sleeve is a **rolled cylinder** first; press-brake steps are secondary at most (e.g. small tabs if added later).

When rolled:

- **Inside bend radius** ≈ sleeve ID / 2 = **14.88 mm**
- For **1 mm 304 SS**, typical minimum inside bend radius is ≈ **1.5× thickness (1.5 mm)** — our radius is **~10×** that limit, which is comfortable.
- For **6061-T6 aluminum**, rolling to this radius is **riskier** (cracking); **5052-H32** or **304 SS** are the safer JLC material choices, matching our architecture notes.

---

## 4. JLC sheet-metal process — what fits our design

Reference: [JLC CNC sheet-metal fabrication guidelines](https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines) and [design rules blog](https://jlccnc.com/blog/sheet-metal-design).

### 4.1 Process flow (recommended for prototype)

```
Flat blank DXF/DWG  →  laser cut (profile + holes + seam relief)  →  roll to cylinder  →  deburr  →  optional hardware
```

Assembly closure (prototype, per architect response):

```
Roll + hose clamp or seam screw  (not production M3 stack-up during gap trials T1–T3)
```

### 4.2 JLC rules vs. our sleeve

| JLC / DFM rule | Typical limit (1 mm sheet) | Our sleeve | Verdict |
|----------------|---------------------------|------------|---------|
| Sheet thickness supported | 0.5–6 mm | 1.0 mm | **OK** |
| Materials | Al, SS, carbon steel, copper | 304 SS or 5052 Al | **OK** |
| Minimum hole diameter | ≥ material thickness | M3 clearance **3.0 mm** (`HEATER_CLAMP_CLEARANCE_DIAMETER_MM`) | **OK** |
| Hole edge to bend / edge | ≥ 2× thickness (≥ 2 mm) | Corner holes inset **3.5 mm** from unfolded edges (7 mm pad / 2) | **OK** |
| Minimum inside bend radius | ≈ 1× t (Al 5052); ≈ 1.5–2× t (304 SS) | Rolled **R ≈ 14.9 mm** | **OK — large margin** |
| Cutting tolerance | ±0.1 mm | ID sensitive to gap trial | Accept with measurement |
| Bending / forming tolerance | ±0.3 mm | Affects effective ID/OD | **Monitor** — see §5 |
| Bend angle tolerance | +1.0° | Single continuous 360° roll (minus gap) | Low sensitivity |
| Panel / blank size | Standard sheets >> 100 mm | ~90 × 57 mm blank | **OK** |

---

## 5. Why this design **is** manufacturable at JLC (sheet metal)

1. **Geometry class matches JLC capability.** A laser-cut rectangular blank rolled into a small cylinder is a standard sheet-metal prototype, explicitly listed in JLC’s rolling/forming scope — not an exotic process.

2. **Blank size is small.** ~90 mm × 57 mm fits easily within JLC panel limits with room for fixturing tabs if needed.

3. **1 mm gauge is in the sweet spot.** Within JLC thickness tables; outer corner radius for 1 mm is ~1.8 mm — irrelevant here because we are roll-forming, not sharp press-brake corners.

4. **Seam gap is manufacturing-friendly.** The 5 mm gap avoids forcing a closed full-circle roll with zero overlap tolerance. It also matches how we assemble the flex heater (wrap with gap). Variant B (no seam, Design 2) is **simpler to cut** (no gap kerf) but harder to assemble — still sheet-metal compatible.

5. **Holes are laser-cut before rolling.** Four M3 clearance holes at unfolded corners are compatible with “hole ≥ thickness” and “hole ≥ 2× t from edge” rules when inset 3.5 mm.

6. **No deep draw, no closed end.** Open cylindrical band — no stamping/drawing die, no bottom cap to form.

7. **Material choice aligns with rolling.** Architecture already specifies **304 SS or aluminum sheet** for T1–T3 trials — both are JLC stock materials.

8. **Cost and lead time fit prototype intent.** JLC sheet-metal prototypes are typically quoted in **2–7 days** for simple parts; our blank is simpler than a multi-bend enclosure.

9. **Explicit project plan already assumes this path.** Architect response Round 2 calls for **laser/waterjet flat pattern → roll → hose clamp/seam screw** before any production CNC sleeve PO.

---

## 6. Why it **may not** be ideal — risks, limits, and “not quite press-brake bending”

### 6.1 It is not a press-brake “bent sheet” part in the usual sense

If “sheet metal bending” is interpreted as **press-brake folds** (flanges, L-brackets, enclosures), this sleeve **does not use that process** for its main shape. It needs **rolling**. JLC offers both under sheet-metal fabrication, but the quote and DFM review must describe a **rolled cylinder**, not a box with bends — otherwise the vendor may mis-classify the job.

### 6.2 Effective ID tolerance vs. fiber gap (critical)

The **2.5 mm diametral annulus** is functionally tight when combined with:

- Laser cut tolerance (±0.1 mm)
- Rolling / springback (±0.3 mm on formed features)
- Material thickness variation

A **±0.3 mm radial error** on ID is **±0.6 mm diametral** — a large fraction of the fiber volume. This is why we **do not freeze production geometry from the first JLC roll** without T1–T3 trials:

| Trial | Diametral extra | Radial gap/side |
|-------|-----------------|-----------------|
| T1 | 1.0 mm | 0.50 mm |
| T2 | 1.5 mm | 0.75 mm |
| T3 | 2.5 mm (current CAD) | 1.25 mm |

**Go/no-go:** axial insert < 5 N, radial lash < 0.3 mm P-P, fiber installs without tear, post-heat lash Δ < 0.2 mm.

### 6.3 Small cylinder diameter

**~30 mm ID** rolled from **1 mm** sheet is feasible but sits on the **small end** of rolling capacity. Shops may need a mandrel close to sleeve ID. Verify with JLC (or alternate vendor) before assuming automatic acceptance — not impossible, but worth an explicit capability check on the quote.

### 6.4 M3 threads in 1 mm wall

CAD applies **clearance holes only** on the sleeve (`apply_m3_thread=False`). **Tapping M3 in 1 mm sheet is not viable** ( insufficient thread engagement). Production intent is **through-clearance in sleeve + threaded partners in thicker insulator/heater stack**, or inserts — do not specify cut threads in the sleeve on a JLC sheet-metal order.

### 6.5 Seam closure and azimuth datum

The 5 mm gap means the sleeve is **not a rigid closed ring** until clamped. Repeatable azimuth alignment depends on the **M3 stack**, base insulator lock features, and seam position — not on the rolled metal alone. Closed-wrap Design 2 removes the seam cold zone but requires **top-insert cartridge assembly** and a different azimuth keying strategy.

### 6.6 Future features not yet in CAD

Early chat noted a future **side optical window** and clamp features. Adding a large cutout after rolling, or tight window edges near the roll direction, increases distortion risk and may violate **hole/feature-to-bend** spacing unless designed on the **flat pattern** before forming.

### 6.7 Material mistakes

**6061-T6 aluminum** rolled to ~15 mm inside radius may crack despite meeting “1 mm thickness” rules. Prefer **5052-H32** or **304 SS** on JLC orders unless the vendor explicitly approves 6061-T6 for this radius.

### 6.8 Production path may leave sheet metal after prototype

Architecture explicitly states **production sleeve CNC runs only after gap-trial sign-off**. JLC sheet metal is the **learning and thermal-path validation** route, not necessarily the high-volume final process. If frozen ID tolerance is tighter than rolling reliably holds, expect migration to **CNC tube, turned sleeve, or laser-cut + welded seam** for production.

### 6.9 Variant comparison (manufacturing angle)

| Variant | Seam cut | Sheet-metal impact |
|---------|----------|-------------------|
| **Design 1** (reference) | 5 mm sleeve / 8 mm heater / 10 mm insulator | Standard rolled wrap; seam aids side vial insert |
| **Design 2** (no radial opening) | None | **Simpler laser profile** (full rectangle); roll to closed ring; vial loads from top |
| **Design 3/4** (adhesive) | Same as 1 / 2 | No M3 holes in sleeve/heater — **easier sheet-metal part** (fewer features) |

---

## 7. Recommended submission package for JLC sheet-metal quote

To avoid misclassification as a “bent bracket” and to get a usable prototype:

1. **Flat pattern DXF/DWG** (not only STEP) with:
   - Outer rectangle **≈ 90.99 × 56.58 mm** (confirm with Fusion Sheet Metal unfold or computed neutral-axis width)
   - **Four Ø3.0 mm holes** at corner positions matching `compute_heater_layout()` in the CAD script
   - Seam: either **5 mm gap between edges** or two parallel edges separated by gap — clearly dimensioned
   - Grain direction note if using aluminum (optional for prototype)

2. **STEP for reference** (`references/Metal_Sleeve.step` or export from Fusion)

3. **Notes block on drawing:**
   - Material: **304 SS 1.0 mm** (or 5052-H32 1.0 mm)
   - Process: **laser cut + roll to cylinder**, ID **29.754 mm** target after form
   - **PROTOTYPE ONLY — SLEEVE_ID_EXTRA_DIAMETRAL_MM = 2.5**
   - Deburr ID bore; no plating required for trial
   - **No tapping** in sleeve; clearance holes only

4. **Quantity:** 3 blanks at IDs corresponding to T1/T2/T3 (adjust flat width by changing developed length / gap — or roll same blank and shim fiber)

5. **Explicitly request rolling** to cylindrical form; state that there are **no press-brake 90° bends**.

---

## 8. Summary verdict

| Question | Answer |
|----------|--------|
| Can JLC sheet-metal fabricate this sleeve? | **Yes, for prototype quantities**, as a **laser-cut flat blank + rolled cylinder**. |
| Is it a typical “sheet metal bending” (press-brake) part? | **No** — primary forming is **rolling**; press-brake rules still apply to hole spacing and bend radius. |
| Is the current CAD design DFM-compatible with JLC rules? | **Mostly yes** — thickness, hole size, edge distances, and bend radius margin are all acceptable. |
| Can we skip straight to production sheet-metal SKU? | **No** — ID tolerance, gap trial (T1–T3), and thermal sign-off must precede batch CNC or repeat JLC orders at frozen dimensions. |
| Main watch-outs | Small-diameter rolling springback; no M3 taps in 1 mm wall; material choice (5052/304); seam vs. closed-wrap assembly trade-off. |

**Bottom line:** The metal sleeve is **well suited to JLC sheet-metal prototyping** when ordered as a **rolled 1 mm cylinder blank**, not as a press-brake bent enclosure. The design is **manufacturable** with standard JLC processes, but **metrology and fit trial** — not the CAD nominal alone — determine whether the **2.5 mm fiber annulus** survives real rolling tolerances.

---

## 9. References

| Source | Location |
|--------|----------|
| CAD script (authoritative geometry) | `Temperature-Module_Flexheater_v1/Temperature-Module_Flexheater_v1.py` |
| STEP export | `references/Metal_Sleeve.step` |
| Gap architecture | `Architect-Response/flex-heater-gap-architecture-clarification.md` |
| T1–T3 trial plan | `Architect-Response/flex-heater-temperature-module-architect-response-round2.md` §2 |
| Variant overview | `CAD Designer Agent/flex-heater-design-variants-summary.md` |
| JLC sheet-metal guidelines | https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines |
| JLC sheet-metal design blog | https://jlccnc.com/blog/sheet-metal-design |
| Design chat (sleeve origin, seam, holes) | [Metal sleeve CAD build](a78e15ed-147f-4373-8f87-950802b934f4) |

---

*Generated from project CAD constants, architecture/audit documents, and design-session history. Recompute flat-pattern width from the CAD script if vial dimensions or gap constants change.*
