"""Flex heater flat-pattern sketch for DXF/DWG export (Fusion 360 entry point).

Single-file script (no imports) to avoid Fusion module caching.
Builds a 2D sketch from the same unfolded dimensions as Temperature-Module_Flexheater_v1.py.

Set FLAT_PATTERN_DESIGN to 1, 2, 3, or 4 before each run (one design per run):
  1 — Lead solder tab 10 x 10 mm outside the left edge (mid-height); corner pads + M3 holes
  2 — Lead solder tab 10 x 10 mm inside the left edge (mid-height); corner pads + M3 holes
  3 — Lead solder tab inside the left edge (mid-height); no corner pads, no holes
  4 — Temperature-Module_Flexheater_v1 match: 7 mm corner pads + M3 holes, no lead tab
"""

import csv
import math
import os
import traceback

import adsk.core
import adsk.fusion

app = adsk.core.Application.get()
ui = app.userInterface

CAD_MM_DECIMAL_PLACES = 2  # linear dimensions in mm (not angles or unitless fractions)

VIAL_DIMS_FALLBACK_MM = {
    "od_glass_body": 27.25,
    "height_body_no_neck": 59.56,
}

SLEEVE_ID_EXTRA_DIAMETRAL_MM = 2.5
SLEEVE_WALL_THICKNESS_RADIAL_MM = 1.0
FLEX_HEATER_THICKNESS_RADIAL_MM = 1.0
FLEX_HEATER_HEIGHT_BODY_FRACTION = 0.75
FLEX_HEATER_GAP_WIDTH_MM = 8.0

# Matches Temperature-Module_Flexheater_v1 heater-stack clamp layout.
HEATER_CLAMP_CORNER_PAD_MM = 7.0
HEATER_CLAMP_CORNER_INSET_MM = HEATER_CLAMP_CORNER_PAD_MM / 2.0
HEATER_CLAMP_CLEARANCE_DIAMETER_MM = 3.0
SOLDER_TAB_MM = 10.0

# --- Run configuration: set to 1, 2, 3, or 4 before each run ---
FLAT_PATTERN_DESIGN = 4

DESIGN_TITLES = {
    1: "Design 1 — outside lead tab, corner pads, M3 holes",
    2: "Design 2 — inside lead tab, corner pads, M3 holes",
    3: "Design 3 — inside lead tab, no corner pads, no holes",
    4: "Design 4 — v1 module match (corner pads + M3 holes, no lead tab)",
}

SKETCH_COMPONENT_NAME = "Flex_Heater_FlatPattern"
SCRIPT_VERSION = "flatpattern-v9-v1-sync"

ANNOTATION_TEXT_HEIGHT_MM = 2.5
ANNOTATION_LAYER_NAME = "Annotations"

AUTO_EXPORT_DXF_PATH = None


def load_vial_dims_mm():
    dims = dict(VIAL_DIMS_FALLBACK_MM)
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        csv_path = os.path.join(
            base, "..", "Temperature-Module_Flexheater_v1", "references", "vial_dimensions.csv"
        )
        csv_path = os.path.normpath(csv_path)
        with open(csv_path, newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row.get("section") not in ("dimension", "derived"):
                    continue
                key = row.get("parameter_id", "").strip()
                raw = row.get("value_cad", "").strip()
                if key and raw:
                    dims[key] = float(raw)
    except Exception:
        app.log("vial_dimensions.csv not loaded; using embedded fallbacks.")
    return {k: round(v, CAD_MM_DECIMAL_PLACES) for k, v in dims.items()}


def sketch_name_for_design(design):
    return f"01_Flex_Heater_Design{design}"


def sleeve_radii_mm(body_od):
    """Inner / outer radii (mm) of the metal sleeve — same as v1."""
    sleeve_id = body_od + SLEEVE_ID_EXTRA_DIAMETRAL_MM
    r_inner = sleeve_id / 2.0
    r_outer = r_inner + SLEEVE_WALL_THICKNESS_RADIAL_MM
    return r_inner, r_outer


def compute_heater_wrap_mm(dims):
    """Unfolded flex-heater width/height and radii — mirrors v1 compute_heater_layout."""
    body_od = dims["od_glass_body"]
    z_body = dims["height_body_no_neck"]
    height_mm = z_body * FLEX_HEATER_HEIGHT_BODY_FRACTION

    _r_sleeve_inner, r_sleeve_outer = sleeve_radii_mm(body_od)
    r_heater_inner = r_sleeve_outer
    r_heater_outer = r_heater_inner + FLEX_HEATER_THICKNESS_RADIAL_MM
    r_mid = (r_heater_inner + r_heater_outer) / 2.0

    d_heater_inner = 2.0 * r_heater_inner
    gap_arc_inner_mm = FLEX_HEATER_GAP_WIDTH_MM * (r_heater_inner / r_mid)
    wrap_width_mm = math.pi * d_heater_inner - gap_arc_inner_mm

    return {
        "height_mm": height_mm,
        "wrap_width_mm": wrap_width_mm,
        "r_heater_inner": r_heater_inner,
        "r_heater_outer": r_heater_outer,
        "gap_arc_inner_mm": gap_arc_inner_mm,
    }


def compute_flat_pattern_mm(dims, design):
    wrap = compute_heater_wrap_mm(dims)
    width_mm = wrap["wrap_width_mm"]
    height_mm = wrap["height_mm"]
    r_heater_inner = wrap["r_heater_inner"]
    r_heater_outer = wrap["r_heater_outer"]

    include_corner_pads = design in (1, 2, 4)
    include_holes = design in (1, 2, 4)
    include_lead_tab = design in (1, 2, 3)

    tab_rect = None
    if include_lead_tab:
        tab_y0 = (height_mm - SOLDER_TAB_MM) / 2.0
        if design == 1:
            tab_rect = (-SOLDER_TAB_MM, tab_y0, 0.0, tab_y0 + SOLDER_TAB_MM)
        else:
            tab_rect = (0.0, tab_y0, SOLDER_TAB_MM, tab_y0 + SOLDER_TAB_MM)

    hole_centers = []
    if include_holes:
        inset = HEATER_CLAMP_CORNER_INSET_MM
        for s_edge, z_edge in (
            (0.0, 0.0),
            (width_mm, 0.0),
            (0.0, height_mm),
            (width_mm, height_mm),
        ):
            x_mm = inset if s_edge == 0.0 else width_mm - inset
            y_mm = inset if z_edge == 0.0 else height_mm - inset
            hole_centers.append((x_mm, y_mm))

    return {
        "design": design,
        "width_mm": round(width_mm, CAD_MM_DECIMAL_PLACES),
        "height_mm": round(height_mm, CAD_MM_DECIMAL_PLACES),
        "hole_centers": [
            (round(x, CAD_MM_DECIMAL_PLACES), round(y, CAD_MM_DECIMAL_PLACES))
            for x, y in hole_centers
        ],
        "hole_diameter_mm": HEATER_CLAMP_CLEARANCE_DIAMETER_MM,
        "corner_pad_mm": HEATER_CLAMP_CORNER_PAD_MM,
        "tab_rect": tab_rect,
        "tab_outside": design == 1,
        "include_corner_pads": include_corner_pads,
        "include_holes": include_holes,
        "include_lead_tab": include_lead_tab,
        "gap_arc_inner_mm": round(wrap["gap_arc_inner_mm"], CAD_MM_DECIMAL_PLACES),
        "r_heater_inner_mm": round(r_heater_inner, CAD_MM_DECIMAL_PLACES),
        "r_heater_outer_mm": round(r_heater_outer, CAD_MM_DECIMAL_PLACES),
    }


def length_converter(design):
    um = design.unitsManager

    def L(mm_val, round_mm=True):
        val = float(mm_val)
        if round_mm:
            val = round(val, CAD_MM_DECIMAL_PLACES)
        return um.convert(val, "mm", "internalUnits")

    return L


def model_pt(sketch, L, x_mm, y_mm):
    model = adsk.core.Point3D.create(L(x_mm), L(y_mm), 0)
    return sketch.modelToSketchSpace(model)


def add_rectangle(sketch, L, x0, y0, x1, y1):
    lines = sketch.sketchCurves.sketchLines
    p0 = model_pt(sketch, L, x0, y0)
    p1 = model_pt(sketch, L, x1, y0)
    p2 = model_pt(sketch, L, x1, y1)
    p3 = model_pt(sketch, L, x0, y1)
    lines.addByTwoPoints(p0, p1)
    lines.addByTwoPoints(p1, p2)
    lines.addByTwoPoints(p2, p3)
    lines.addByTwoPoints(p3, p0)


def add_diameter_dimension(sketch, L, circle, text_x_mm, text_y_mm):
    text_pt = model_pt(sketch, L, text_x_mm, text_y_mm)
    sketch.sketchDimensions.addDiameterDimension(circle, text_pt)


def add_linear_dimension(sketch, L, x0, y0, x1, y1, text_x_mm, text_y_mm, horizontal):
    lines = sketch.sketchCurves.sketchLines
    p0 = model_pt(sketch, L, x0, y0)
    p1 = model_pt(sketch, L, x1, y1)
    dim_line = lines.addByTwoPoints(p0, p1)
    dim_line.isConstruction = True
    text_pt = model_pt(sketch, L, text_x_mm, text_y_mm)
    orientation = (
        adsk.fusion.DimensionOrientations.HorizontalDimensionOrientation
        if horizontal
        else adsk.fusion.DimensionOrientations.VerticalDimensionOrientation
    )
    sketch.sketchDimensions.addDistanceDimension(
        dim_line.startSketchPoint,
        dim_line.endSketchPoint,
        orientation,
        text_pt,
    )


def add_leader_line(sketch, L, x0_mm, y0_mm, x1_mm, y1_mm):
    lines = sketch.sketchCurves.sketchLines
    line = lines.addByTwoPoints(
        model_pt(sketch, L, x0_mm, y0_mm),
        model_pt(sketch, L, x1_mm, y1_mm),
    )
    line.isConstruction = True


def add_sketch_label(
    sketch,
    L,
    text,
    x_mm,
    y_mm,
    box_w_mm,
    box_h_mm,
    h_align=None,
    v_align=None,
):
    """Place multiline sketch text; tries createInput3/2 and 4/5-arg setAsMultiLine."""
    if h_align is None:
        h_align = adsk.core.HorizontalAlignments.LeftHorizontalAlignment
    if v_align is None:
        v_align = adsk.core.VerticalAlignments.TopVerticalAlignment

    texts = sketch.sketchTexts
    escaped = text.replace("'", "''")
    corner_model = adsk.core.Point3D.create(L(x_mm), L(y_mm), 0)
    diag_model = adsk.core.Point3D.create(L(x_mm + box_w_mm), L(y_mm + box_h_mm), 0)
    point_pairs = [(corner_model, diag_model)]
    try:
        point_pairs.append(
            (
                sketch.modelToSketchSpace(corner_model),
                sketch.modelToSketchSpace(diag_model),
            )
        )
    except Exception:
        pass

    def make_inputs():
        if hasattr(texts, "createInput3"):
            yield lambda: texts.createInput3(
                f"'{escaped}'",
                adsk.core.ValueInput.createByReal(L(ANNOTATION_TEXT_HEIGHT_MM)),
            )
            yield lambda: texts.createInput3(
                f"'{escaped}'",
                adsk.core.ValueInput.createByString(f"{ANNOTATION_TEXT_HEIGHT_MM} mm"),
            )
        if hasattr(texts, "createInput2"):
            yield lambda: texts.createInput2(text, L(ANNOTATION_TEXT_HEIGHT_MM))

    arg_sets = [(c, d, h_align, v_align) for c, d in point_pairs]
    arg_sets += [(c, d, h_align, v_align, 0) for c, d in point_pairs]

    for make_input in make_inputs():
        for args in arg_sets:
            try:
                text_input = make_input()
                text_input.setAsMultiLine(*args)
                sketch_text = texts.add(text_input)
                if sketch_text:
                    try:
                        sketch_text.explode()
                    except Exception:
                        pass
                    return True
            except Exception:
                continue

    app.log(f"Sketch label skipped: {text[:70]}")
    return False


def build_label_layout(pattern):
    """Non-overlapping annotation boxes; callouts sit outside the body where possible."""
    w = pattern["width_mm"]
    h = pattern["height_mm"]
    pad = pattern["corner_pad_mm"]
    tab = pattern["tab_rect"]
    hole_d = pattern["hole_diameter_mm"]
    tab_cy = (tab[1] + tab[3]) / 2.0 if tab else h / 2.0

    if pattern["include_corner_pads"]:
        active_text = "Active heating zone:\nfull heater area except cold corner pads"
    elif pattern["include_lead_tab"]:
        active_text = "Active heating zone:\nfull heater area except lead solder pads"
    else:
        active_text = "Active heating zone:\nfull heater rectangle"

    if pattern["include_lead_tab"] and pattern["tab_outside"]:
        active_x = w * 0.12
        active_y = h * 0.50
        active_w = w * 0.82
    elif pattern["include_lead_tab"]:
        active_x = w * 0.28
        active_w = w * 0.66
        active_y = tab[3] + 4.0
        if active_y + 11.0 > h - 4.0:
            active_y = max(tab[1] - 14.0, pad + 2.0)
    else:
        active_x = w * 0.12
        active_y = h * 0.50
        active_w = w * 0.76

    labels = [
        {
            "text": f"{w:.1f} mm x {h:.1f} mm flexible heater body",
            "x": w * 0.12,
            "y": h + 24.0,
            "w": w * 0.76,
            "h": 7.0,
            "h_align": adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
            "v_align": adsk.core.VerticalAlignments.TopVerticalAlignment,
            "leader_from": None,
            "leader_to": None,
        },
        {
            "text": active_text,
            "x": active_x,
            "y": active_y,
            "w": active_w,
            "h": 11.0,
            "h_align": adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
            "v_align": adsk.core.VerticalAlignments.TopVerticalAlignment,
            "leader_from": None,
            "leader_to": None,
        },
    ]

    if pattern["include_corner_pads"]:
        labels.append(
            {
                "text": f"{pad:.0f} mm x {pad:.0f} mm\ncold corner mounting pads",
                "x": 0.0,
                "y": -30.0,
                "w": 46.0,
                "h": 10.0,
                "h_align": adsk.core.HorizontalAlignments.LeftHorizontalAlignment,
                "v_align": adsk.core.VerticalAlignments.TopVerticalAlignment,
                "leader_from": (pad + 6.0, -6.0),
                "leader_to": (pad / 2.0, 0.0),
            }
        )

    if pattern["include_holes"]:
        labels.append(
            {
                "text": f"M3 holes\nØ{hole_d:.1f} mm",
                "x": w - 46.0,
                "y": -30.0,
                "w": 46.0,
                "h": 8.0,
                "h_align": adsk.core.HorizontalAlignments.LeftHorizontalAlignment,
                "v_align": adsk.core.VerticalAlignments.TopVerticalAlignment,
                "leader_from": (w - pad - 4.0, -6.0),
                "leader_to": (w - HEATER_CLAMP_CORNER_INSET_MM, HEATER_CLAMP_CORNER_INSET_MM),
            }
        )

    if pattern["include_lead_tab"]:
        lead_text = (
            f"Lead solder pads\n{SOLDER_TAB_MM:.0f} x {SOLDER_TAB_MM:.0f} mm "
            f"({'outside' if pattern['tab_outside'] else 'inside'} left edge)"
        )
        tab_cx = (tab[0] + tab[2]) / 2.0
        labels.append(
            {
                "text": lead_text,
                "x": min(tab[0], 0.0) - 46.0,
                "y": tab_cy - 6.0,
                "w": 44.0,
                "h": 10.0,
                "h_align": adsk.core.HorizontalAlignments.LeftHorizontalAlignment,
                "v_align": adsk.core.VerticalAlignments.TopVerticalAlignment,
                "leader_from": (min(tab[0], 0.0) - 2.0, tab_cy),
                "leader_to": (tab_cx, tab_cy),
            }
        )
    else:
        gap = pattern["gap_arc_inner_mm"]
        labels.append(
            {
                "text": (
                    f"Wrap seam gap\n{gap:.1f} mm arc at inner radius\n"
                    "(centred on left edge in flat pattern)"
                ),
                "x": -46.0,
                "y": h * 0.42,
                "w": 44.0,
                "h": 12.0,
                "h_align": adsk.core.HorizontalAlignments.LeftHorizontalAlignment,
                "v_align": adsk.core.VerticalAlignments.TopVerticalAlignment,
                "leader_from": (-4.0, h * 0.45),
                "leader_to": (0.0, h * 0.45),
            }
        )

    return labels


def add_area_annotations(sketch, L, pattern):
    labels = build_label_layout(pattern)

    placed = 0
    for spec in labels:
        if add_sketch_label(
            sketch,
            L,
            spec["text"],
            spec["x"],
            spec["y"],
            spec["w"],
            spec["h"],
            spec["h_align"],
            spec["v_align"],
        ):
            placed += 1
        if spec["leader_from"] is not None and spec["leader_to"] is not None:
            fx, fy = spec["leader_from"]
            tx, ty = spec["leader_to"]
            add_leader_line(sketch, L, fx, fy, tx, ty)

    return placed, len(labels)


def append_dxf_text_annotations(dxf_path, pattern):
    """Append TEXT entities to a DXF when Fusion sketch text is unavailable."""
    th = ANNOTATION_TEXT_HEIGHT_MM
    line_gap = th * 1.35

    blocks = []
    for spec in build_label_layout(pattern):
        lines = spec["text"].split("\n")
        x_mm = spec["x"]
        y_mm = spec["y"] + spec["h"] - th
        for line in lines:
            safe = line.strip()
            if not safe:
                continue
            blocks.append(
                "  0\nTEXT\n  8\n{layer}\n 10\n{x:.2f}\n 20\n{y:.2f}\n 30\n0.0\n 40\n{h:.2f}\n  1\n{text}\n".format(
                    layer=ANNOTATION_LAYER_NAME,
                    x=x_mm,
                    y=y_mm,
                    h=th,
                    text=safe,
                )
            )
            y_mm -= line_gap

    with open(dxf_path, "r", encoding="utf-8", errors="replace") as handle:
        content = handle.read()

    marker = "  0\nENDSEC"
    idx = content.rfind(marker)
    if idx < 0:
        return False

    insert = "".join(blocks) + marker
    updated = content[:idx] + insert + content[idx + len(marker) :]

    layer_table_marker = "  0\nENDTAB"
    if ANNOTATION_LAYER_NAME not in content:
        layer_def = (
            "  0\nLAYER\n  2\n{layer}\n 70\n0\n 62\n7\n  6\nCONTINUOUS\n".format(
                layer=ANNOTATION_LAYER_NAME
            )
        )
        lidx = updated.find(layer_table_marker)
        if lidx >= 0:
            updated = updated[:lidx] + layer_def + updated[lidx:]

    with open(dxf_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(updated)
    return True


def delete_component_by_name(parent, name):
    for i in range(parent.occurrences.count - 1, -1, -1):
        occ = parent.occurrences.item(i)
        if occ.component.name == name:
            occ.deleteMe()


def build_annotation_notes(pattern):
    notes = []
    for spec in build_label_layout(pattern):
        notes.append(spec["text"].replace("\n", " "))
    return tuple(notes)


def build_flat_pattern_sketch(fusion_design, pattern):
    design_number = pattern["design"]
    L = length_converter(fusion_design)
    root = fusion_design.rootComponent
    delete_component_by_name(root, SKETCH_COMPONENT_NAME)

    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = SKETCH_COMPONENT_NAME

    sketch = comp.sketches.add(comp.xYConstructionPlane)
    sketch.name = sketch_name_for_design(design_number)

    w = pattern["width_mm"]
    h = pattern["height_mm"]
    pad = pattern["corner_pad_mm"]

    add_rectangle(sketch, L, 0.0, 0.0, w, h)

    if pattern["include_corner_pads"]:
        add_rectangle(sketch, L, 0.0, 0.0, pad, pad)
        add_rectangle(sketch, L, w - pad, 0.0, w, pad)
        add_rectangle(sketch, L, 0.0, h - pad, pad, h)
        add_rectangle(sketch, L, w - pad, h - pad, w, h)

    if pattern["include_lead_tab"]:
        tab = pattern["tab_rect"]
        add_rectangle(sketch, L, tab[0], tab[1], tab[2], tab[3])

    first_hole = None
    if pattern["include_holes"]:
        hole_r = pattern["hole_diameter_mm"] / 2.0
        circles = sketch.sketchCurves.sketchCircles
        for x_mm, y_mm in pattern["hole_centers"]:
            center = model_pt(sketch, L, x_mm, y_mm)
            circle = circles.addByCenterRadius(center, L(hole_r))
            if first_hole is None:
                first_hole = circle

    add_linear_dimension(sketch, L, 0.0, h + 8.0, w, h + 8.0, w / 2.0, h + 12.0, True)
    add_linear_dimension(sketch, L, w + 8.0, 0.0, w + 8.0, h, w + 12.0, h / 2.0, False)

    if pattern["include_corner_pads"]:
        add_linear_dimension(sketch, L, 0.0, -8.0, pad, -8.0, pad / 2.0, -12.0, True)
        add_linear_dimension(sketch, L, -8.0, 0.0, -8.0, pad, -12.0, pad / 2.0, False)

    if pattern["include_lead_tab"]:
        tab = pattern["tab_rect"]
        tab_dim_y = tab[1] - 8.0
        tab_dim_text_x = tab[0] - 12.0 if pattern["tab_outside"] else tab[2] + 12.0
        add_linear_dimension(
            sketch, L, tab[0], tab_dim_y, tab[2], tab_dim_y, tab_dim_text_x, tab[1] - 4.0, True
        )

    if first_hole is not None:
        add_diameter_dimension(sketch, L, first_hole, pad + 14.0, pad + 6.0)

    labels_placed, labels_total = add_area_annotations(sketch, L, pattern)
    annotations = build_annotation_notes(pattern)
    return sketch, comp, annotations, labels_placed, labels_total


def export_sketch_dxf(sketch, export_path, pattern, labels_placed, labels_total):
    folder = os.path.dirname(export_path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    sketch.saveAsDXF(export_path)
    if labels_placed < labels_total:
        append_dxf_text_annotations(export_path, pattern)


def run(_context: str):
    try:
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            raise RuntimeError("Open or create a Fusion design before running this script.")

        if FLAT_PATTERN_DESIGN not in (1, 2, 3, 4):
            raise ValueError("FLAT_PATTERN_DESIGN must be 1, 2, 3, or 4.")

        dims = load_vial_dims_mm()
        pattern = compute_flat_pattern_mm(dims, FLAT_PATTERN_DESIGN)
        sketch, _comp, annotations, labels_placed, labels_total = build_flat_pattern_sketch(
            design, pattern
        )

        export_msg = ""
        if AUTO_EXPORT_DXF_PATH:
            export_sketch_dxf(
                sketch, AUTO_EXPORT_DXF_PATH, pattern, labels_placed, labels_total
            )
            export_msg = f"\nDXF exported to:\n{AUTO_EXPORT_DXF_PATH}"

        notes = "\n".join(f"  - {line}" for line in annotations)
        if labels_placed == labels_total:
            label_msg = f"On-sketch labels: {labels_placed}/{labels_total} placed."
        elif labels_placed > 0:
            label_msg = (
                f"On-sketch labels: {labels_placed}/{labels_total} placed "
                "(see leader lines for targets)."
            )
        else:
            label_msg = (
                f"On-sketch labels: 0/{labels_total} (Fusion text API skipped; "
                "leader lines and dimensions added; DXF export injects text if enabled)."
            )

        ui.messageBox(
            f"Flex heater flat-pattern sketch created ({SCRIPT_VERSION}).\n\n"
            f"{DESIGN_TITLES[FLAT_PATTERN_DESIGN]}\n"
            f"FLAT_PATTERN_DESIGN = {FLAT_PATTERN_DESIGN}\n\n"
            f"Unfolded size: {pattern['width_mm']:.2f} mm x "
            f"{pattern['height_mm']:.2f} mm\n"
            f"Seam gap (inner arc): {pattern['gap_arc_inner_mm']:.2f} mm\n"
            f"Inner wrap radius: {pattern['r_heater_inner_mm']:.2f} mm\n"
            f"Component: {SKETCH_COMPONENT_NAME}\n"
            f"Sketch: {sketch_name_for_design(FLAT_PATTERN_DESIGN)}\n"
            f"{label_msg}\n\n"
            "Area descriptions:\n"
            f"{notes}\n\n"
            "Export: right-click the sketch > Save As DXF."
            f"{export_msg}"
        )
    except Exception:
        app.log(f"Failed:\n{traceback.format_exc()}")
        if ui:
            ui.messageBox(f"Script failed:\n{traceback.format_exc()}")
