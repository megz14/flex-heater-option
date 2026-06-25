# Flex Heater Temperature Module — Four CAD Design Variants

Summary of the four Fusion 360 parametric scripts created for the coaxial temperature module (glass vial, metal sleeve, flex heater, side insulator, optional base). All designs share the same vial reference geometry and coordinate system.

**Workspace:** `Flex Heater Option`  
**Units:** millimetres  
**Coordinate system:** vial bottom on the XY plane, axis +Z (bottom at Z = 0)  
**CAD precision:** all parametric **linear dimensions in mm** use at most **2 decimal places** (e.g. 27.25 mm, 59.56 mm). `CAD_MM_DECIMAL_PLACES = 2` rounds mm inputs before Fusion conversion; `value_cad` in CSV is in mm to 2 dp. Angles, body-height fractions, and trigonometric sketch coordinates are not rounded to 2 dp. Trial measurement columns retain full precision.

---

## Overview

| # | Folder | Script | Radial seam cuts | Heater retention | Insulator axis holes (M4) |
|---|--------|--------|------------------|------------------|---------------------------|
| 1 | `Temperature-Module_Flexheater_v1` | `Temperature-Module_Flexheater_v1.py` | Yes (5 / 8 / 10 mm) | M3 screws (4 holes) | 3 (+Y, +X, −X) |
| 2 | `Temperature-Module_Flexheater-NoRadialOpening` | `Temperature-Module_Flexheater-NoRadialOpening.py` | No (continuous rings) | M3 screws (4 holes) | 4 (+Y, +X, −Y, −X) |
| 3 | `Temperature-Module_Flexheater_AdhesiveBased` | `Temperature-Module_Flexheater_AdhesiveBased.py` | Yes (5 / 8 / 10 mm) | Adhesive bands | 3 (+Y, +X, −X) |
| 4 | `Temperature-Module_Flexheater_AdhesiveBased_NoRadialOpening` | `Temperature-Module_Flexheater_AdhesiveBased_NoRadialOpening.py` | No (continuous rings) | Adhesive bands | 4 (+Y, +X, −Y, −X) |

**Companion flat pattern (2D export):** `Flex heater designs/Flex heater designs.py` — unfolded heater sketch for DXF/DWG; aligned with design 1 hole layout (M3, 7×7 mm pads, 8 mm seam gap).

---

## Shared geometry (all four designs)

### Vial (Glass_Vial)

- Parametric borosilicate glass vial from `references/vial_dimensions.csv` (each script folder has a copy; fallbacks embedded in code).
- Default body OD **27.25 mm**, body height (no neck) **59.56 mm**.
- Revolved hollow body; light blue transparent appearance when assigned.

### Metal sleeve (Metal_Sleeve)

- Cylindrical annulus around the glass body.
- Sleeve ID = glass body OD + **2.5 mm** diametral gap.
- Wall thickness **1.0 mm** radial.
- Height **85%** of body height, plus **2.0 mm** extension below XY (sleeve base at **Z = −2 mm**).
- Aluminum / metal appearance.

### Flex heater (Flex_Heater)

- Annulus on metal sleeve OD, **1.0 mm** radial thickness.
- **Designs 1 & 2:** heater top at **75%** of body height (from sleeve base Z = −2 mm).
- **Designs 3 & 4:** same span — **Z = −2 mm** through **75%** body height (`FLEX_HEATER_BOTTOM_EXTENSION_MM = 2.0`).
- Kapton / polyimide amber appearance **RGB (204, 119, 34)**.

### Side insulator (Side_Insulator)

- Annulus around flex heater; ID gap **2.5 mm** diametral; wall **5.0 mm** radial.
- Full sleeve height (from Z = −2 mm).
- **Main wall** — heater annulus region.
- **Lower wall** — from flange top (Z = −2 mm) down through heater stack.
- **Bottom flange** — **5 mm** tall (−Z from Z = −2 mm; floor at **Z = −7 mm**); inner ID = vial OD − **4 mm**.
- **Vial neck collar** — **2 mm** tall (+Z from Z = −2 mm to XY); **2 mm** wall; supports vial at bottom.
- **Inner fillet** — **1 mm** at bottom-flange floor (CNC / deburr).
- Beige appearance **RGB (222, 196, 168)**.

### Base insulator (Base_Insulator) — optional

- Controlled by `BUILD_BASE_INSULATOR` (default **False** in all scripts).
- Circular disk OD **100 mm**, height **11 mm**; top face at sleeve base **Z = −2 mm**.
- Centre hole, peripheral holes/pockets, vial collar, neck collar around side insulator.
- Disabled by default to avoid visual confusion between base pocket top (Z = −5 mm) and side-insulator bottom flange.

### Script behaviour

- Re-running a script **deletes and rebuilds** components listed in `SCRIPT_COMPONENT_NAMES`.
- Timeline features use numbered prefixes (`01_`, `02_`, …).
- Each component is built in its own occurrence; `new_comp()` activates the target component before features are added.

---

## Design 1 — Primary (M3 + radial seams)

**Folder:** `Temperature-Module_Flexheater_v1`

### Purpose

Reference implementation: circumferential seam cuts for wrap assembly and **M3 screw retention** through metal sleeve, flex heater, and side insulator.

### Radial gap cuts (centred on world **−Y**)

| Component | Gap width (arc at mid-radius) |
|-----------|-------------------------------|
| Metal sleeve | 5 mm |
| Flex heater | 8 mm |
| Side insulator | 10 mm |

### M3 clamp holes

- **4 holes** per clamped component (sleeve, heater, insulator): bottom seam, bottom far, top seam, top far.
- **Ø3 mm** clearance; **7×7 mm** corner pads; **3.5 mm** inset from wrap edges.
- Holes 1+3 and 2+4 share azimuth (seam side / far side).

### Side insulator extras

- **3 M4 axis holes** on bottom flange at +Y, +X, −X (90° apart; **−Y omitted** — seam side).

### Build order

1. Glass vial  
2. Metal sleeve (+ gap cut + M3)  
3. Flex heater (+ gap cut + M3)  
4. Side insulator (+ M3 + axis holes + gap cut)  
5. Base insulator (if enabled)

---

## Design 2 — No radial opening (M3, full wrap)

**Folder:** `Temperature-Module_Flexheater-NoRadialOpening`

### Purpose

Same stack and **M3 retention** as design 1, but **no circumferential seam cuts** on sleeve, heater, or side insulator — continuous rings for manufacturing or assembly concepts that do not need a visible gap.

### M3 hole layout

- M3 positions follow an **imaginary vertical seam at world −Y**.
- Full-wrap flat pattern: unfold width = **π × heater inner diameter**; seam at **s = 0** → **−Y**.
- Same 4-hole pattern and pad geometry as design 1.

### Side insulator extras

- **4 M4 axis holes** at +Y, +X, **−Y**, −X (full 90° quadrature — no seam conflict).

### Build order

Same as design 1 (no `Heater_Adhesive` component).

---

## Design 3 — Adhesive retention + radial seams

**Folder:** `Temperature-Module_Flexheater_AdhesiveBased`

### Purpose

**No M3 holes** on sleeve, heater, or insulator. Heater held by **yellow adhesive bands** on the sleeve OD at bottom and top of the heater span. Radial seam cuts retained (same widths as design 1).

### Heater adhesive (Heater_Adhesive)

- Separate component; **bright yellow** appearance **RGB (255, 255, 0)** — distinct from Kapton heater.
- Annulus on sleeve OD: inner radius = heater inner radius; **0.5 mm** radial overlap onto heater.
- **Bottom band:** Z = **−2 mm** for **5%** of body height (~2.98 mm).
- **Top band:** **70%** to **75%** of body height.
- Appearance applied to **all adhesive bodies** (bottom and top bands).

### M3 / clamping

- `add_heater_clamp_holes` exists in code but is **not called** on sleeve, heater, or insulator.

### Side insulator extras

- **3 M4 axis holes** (+Y, +X, −X) — seam at −Y.

### Build order

1. Glass vial  
2. Metal sleeve (+ gap cut)  
3. **Heater adhesive** (bottom + top bands)  
4. Flex heater (+ gap cut)  
5. Side insulator (+ axis holes + gap cut)  
6. Base insulator (if enabled)

---

## Design 4 — Adhesive retention, no radial opening

**Folder:** `Temperature-Module_Flexheater_AdhesiveBased_NoRadialOpening`

### Purpose

Combines design 3 (**adhesive bands, no M3**) with design 2 (**continuous rings, no gap cuts**). Full-wrap layout for adhesive and heater; imaginary seam at −Y only where still referenced (e.g. base neck gap when base is built).

### Differences from design 3

| Feature | Design 3 | Design 4 |
|---------|----------|----------|
| Radial gap on sleeve / heater / insulator | Yes | **No** |
| Heater adhesive | Full rings (no gap cut) | Full rings |
| Insulator axis holes | 3 | **4** (+Y, +X, −Y, −X) |
| `compute_heater_layout` | Seam-based wrap | Full circumference |

### Build order

Same as design 3.

---

## Key dimensions reference (default vial CSV)

| Parameter | Value (mm) |
|-----------|------------|
| Glass body OD | 27.25 |
| Body height (no neck) | 59.56 |
| Sleeve base Z | −2.0 |
| Sleeve top Z (~85% body) | ~50.6 |
| Flex heater top Z (75% body) | ~44.7 |
| Side insulator flange floor Z | −7.0 |
| Adhesive band height (each) | ~2.98 (5% of 59.56 mm body) |

---

## Appearances summary

| Part | Colour / material |
|------|-------------------|
| Glass vial | Light blue transparent glass |
| Metal sleeve | Aluminum / steel grey |
| Flex heater | Kapton amber (204, 119, 34) |
| Heater adhesive (designs 3 & 4 only) | Bright yellow (255, 255, 0) |
| Side / base insulator | Beige (222, 196, 168) |

---

## How to run

1. Open or create a Fusion 360 design.
2. Add the desired script folder as a Fusion script/add-in (each folder contains `.py`, `.manifest`, and `references/vial_dimensions.csv`).
3. Run the script from the Scripts and Add-Ins dialog.
4. Set `BUILD_BASE_INSULATOR = True` in the script when the base insulator should be generated.
5. For 2D heater export, run `Flex heater designs/Flex heater designs.py` separately and set `FLAT_PATTERN_DESIGN` (1, 2, or 3) before each run.

---

## Design decision matrix

Use this table to pick a variant:

| Requirement | Recommended design |
|-------------|-------------------|
| Physical seam gap for wrap assembly + M3 screws | **1** |
| Continuous sleeve/heater/insulator + M3 screws | **2** |
| Adhesive retention + seam gaps for assembly | **3** |
| Adhesive retention + full continuous wrap | **4** |
| Four insulator mounting holes on bottom flange | **2** or **4** |
| Three insulator holes (avoid −Y seam) | **1** or **3** |

---

## Related project files

| Path | Description |
|------|-------------|
| `references/vial_dimensions.csv` | Shared vial dimension source (per-script copies) |
| `Flex heater designs/Flex heater designs.py` | 2D flat pattern for fabrication export |
| `Audit/` | Design audit notes and verdicts |
| `Architect-Response/` | Architecture clarifications and datum chain |
| `flex_heater_analysis.tex` | Thermal / mechanical analysis document |

---

*Generated for the CAD Designer Agent workflow. Update this file when script constants or component topology change.*
