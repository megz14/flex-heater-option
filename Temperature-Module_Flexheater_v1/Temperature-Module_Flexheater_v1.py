"""Temperature module with flex heater (v1).

Timeline conventions
--------------------
1. All geometry is built in millimetres (matches references/vial_dimensions.csv).
2. World origin: vial stands on the XY plane, axis +Z (bottom at Z = 0).
3. Each timeline feature is prefixed with a step number (01_, 02_, …).
4. Dimensions are loaded from references/vial_dimensions.csv when available;
   embedded fallbacks mirror the CSV value_cad column.
5. Provisional constants carry a _PLACEHOLDER suffix in comments.
6. Re-running the script deletes and replaces components listed in SCRIPT_COMPONENT_NAMES.
"""

import csv
import math
import os
import traceback

import adsk.core
import adsk.fusion

app = adsk.core.Application.get()
ui = app.userInterface

# Parametric linear dimensions are stored and passed to Fusion rounded to this many
# decimal places in millimetres (mm). Angles, unitless fractions, and derived sketch
# coordinates from trigonometry are not rounded to 2 dp.
CAD_MM_DECIMAL_PLACES = 2

# =============================================================================
# Fallback dimensions (mm) — keep in sync with references/vial_dimensions.csv
# =============================================================================
VIAL_DIMS_FALLBACK_MM = {
    "od_glass_body": 27.25,
    "height_body_no_neck": 59.56,
    "height_total_with_neck": 70.04,
    "height_neck": 10.47,
    "id_vial_opening": 16.82,
    "od_vial_mouth_thread": 23.46,
    "top_rim_od": 21.57,
    "rim_thickness": 2.37,
}

# Not measured; thin flat bottom for bottom-view PAT glass path.
BOTTOM_GLASS_THICKNESS_MM = 1.2  # _PLACEHOLDER — update after measurement

# Metal sleeve around the glass body (heater annulus + wall).
# Sleeve ID = glass body OD + 2.5 mm (gap for glass / woven-fiber heater sheet).
SLEEVE_ID_EXTRA_DIAMETRAL_MM = 2.5
# Radial metal wall thickness (1 mm).
SLEEVE_WALL_THICKNESS_RADIAL_MM = 1.0
# Sleeve height as a fraction of the glass body height (no neck).
SLEEVE_HEIGHT_BODY_FRACTION = 0.85
# Below-XY extension for metal sleeve and Bottom_Heater vial hold (10% body height).
SLEEVE_BOTTOM_BODY_FRACTION_EXT = 0.10

# Flex heater wrapped on the metal sleeve OD.
FLEX_HEATER_THICKNESS_RADIAL_MM = 1.0
# Diametral gap (top ring ID − sleeve OD) = 2 × heater OD = 4 × radial thickness.
TOP_INSULATOR_RING_GAP_FROM_SLEEVE_OD_DIAMETRAL_MM = (
    4.0 * FLEX_HEATER_THICKNESS_RADIAL_MM
)
# Height as a fraction of glass body height (no neck); Z = 0 to 75% (10% sleeve exposed
# above heater when sleeve height is 85% of body).
FLEX_HEATER_HEIGHT_BODY_FRACTION = 0.75
# Radial wrap gap (flat-sheet seam) centred on world -Y; arc width at mid-radius
# on the flex heater. M3 clamp holes on sleeve/heater/insulator follow compute_heater_layout.
FLEX_HEATER_GAP_WIDTH_MM = 8.0
# Metal sleeve seam cut; M3 clamp layout still follows FLEX_HEATER_GAP_WIDTH_MM above.
METAL_SLEEVE_GAP_WIDTH_MM = 5.0
# Insulator wrap gap is wider (10 mm at mid-radius) for assembly access.
INSULATOR_GAP_WIDTH_MM = 10.0
# Kapton / polyimide amber (#CC7722) from product reference.
KAPTON_COLOR_RGB = (204, 119, 34)
# Annulus between metal sleeve OD and side insulator ID (flex heater + clearance).
# Diametral gap from flex heater OD to side insulator ID (10 mm; sleeve-to-insulator
# annulus is heater thickness + this value).
INSULATOR_ID_EXTRA_DIAMETRAL_MM = 10.0
INSULATOR_WALL_THICKNESS_RADIAL_MM = 6.0
# Bottom_Heater: vial hold (inside side-insulator ID) plus wrap annulus from
# Z = -10% - 5 mm to -10% body. Side_Insulator wrap spans -10% body to 85% body.
SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM = 5.0
# Vial seat on Bottom_Heater (bottom flange + vial neck): ID = glass body OD - 4 mm.
SIDE_INSULATOR_VIAL_HOLD_OD_REDUCTION_MM = 4.0
SIDE_INSULATOR_VIAL_NECK_WALL_THICKNESS_RADIAL_MM = 2.0
# Inner fillet on vial-hold bore at Z = -10% body height - 0.5 cm (flange floor).
SIDE_INSULATOR_VIAL_NECK_INNER_FILLET_MM = 5.0
SIDE_INSULATOR_VIAL_NECK_INNER_FILLET_Z_OFFSET_MM = 5.0
# Top cap: metal sleeve ID to side insulator OD; Z = 85% to 90% body height (no neck).
TOP_INSULATOR_Z_BODY_FRACTION_START = 0.85
TOP_INSULATOR_Z_BODY_FRACTION_END = 0.90
# Join ring below cap: Z = 75% to 85%; gaps at sleeve OD and side-insulator ID.
TOP_INSULATOR_RING_Z_BODY_FRACTION_START = 0.75
TOP_INSULATOR_RING_Z_BODY_FRACTION_END = 0.85
TOP_INSULATOR_RING_GAP_FROM_INSULATOR_ID_RADIAL_MM = 0.5
# Side-insulator M3 retention bands: 5 x 60 deg pitch, 60 deg gap at -Y seam.
INSULATOR_BAND_M3_COUNT = 5
INSULATOR_BAND_M3_ANGULAR_PITCH_DEG = 60.0
INSULATOR_BAND_M3_ANGULAR_GAP_DEG = 60.0
# Axial M3 band on wrap annulus: Z = (-10% - 5 mm) to (-10% - 5 mm + 10 mm); 6 x 60 deg.
BOTTOM_WRAP_AXIAL_M3_COUNT = 6
BOTTOM_WRAP_AXIAL_M3_Z_HEIGHT_MM = 10.0
BOTTOM_WRAP_AXIAL_M3_ANGULAR_PITCH_DEG = 60.0
# Beige tone for side and base insulator appearance.
INSULATOR_COLOR_RGB = (222, 196, 168)
# Circular base insulator under the stack (top face at metal-sleeve bottom).
BASE_INSULATOR_OD_MM = 100.0
BASE_INSULATOR_HEIGHT_MM = 11.0
BASE_INSULATOR_HOLE_OD_REDUCTION_MM = 2.3  # centre hole OD = glass body OD - 2.3 mm
# Collar around the annular insulator (+Z from base top face).
BASE_INSULATOR_NECK_RELAX_GAP_DIAMETRAL_MM = 1.0  # neck ID = side insulator OD + 1 mm
BASE_INSULATOR_NECK_WALL_THICKNESS_RADIAL_MM = 5.0
BASE_INSULATOR_NECK_HEIGHT_MM = 15.0  # +Z; spans bottom insulator hole row at Z = 5 mm
# Six vertical holes through the base disk (between neck OD and base OD).
BASE_INSULATOR_PERIPHERAL_HOLE_COUNT = 6
BASE_INSULATOR_PERIPHERAL_HOLE_DIAMETER_MM = 5.0
# Circular pockets at the same radial ring (+Z from base top face, cut -Z).
BASE_INSULATOR_PERIPHERAL_POCKET_DIAMETER_MM = 9.0
BASE_INSULATOR_PERIPHERAL_POCKET_DEPTH_MM = 6.0
# Centre collar to support the glass vial (+Z from base top face).
BASE_INSULATOR_VIAL_NECK_WALL_THICKNESS_RADIAL_MM = 1.0
# Circular pocket from base bottom face (OD = wrap-insulator neck OD).
BASE_INSULATOR_BOTTOM_POCKET_DEPTH_MM = 8.0
# Machining-friendly radii on pocket floors and collar-to-base junctions.
BASE_INSULATOR_POCKET_FILLET_MM = 1.0
BASE_INSULATOR_NECK_COLLAR_FILLET_MM = 0.75
BASE_INSULATOR_VIAL_COLLAR_FILLET_MM = 0.5  # limited by 1 mm vial-collar wall
# Heater-stack clamp (flex heater, metal sleeve, side insulator): M3 in 7 mm corner pads.
HEATER_CLAMP_CORNER_PAD_MM = 7.0
HEATER_CLAMP_CORNER_INSET_MM = HEATER_CLAMP_CORNER_PAD_MM / 2.0
HEATER_CLAMP_CLEARANCE_DIAMETER_MM = 3.0
# Modeled internal M3x0.5 (6H) tap drill for threaded holes on insulators.
M3_TAPPED_HOLE_DIAMETER_MM = 2.5
M3_THREAD_TYPE = "ISO Metric profile"
M3_THREAD_DESIGNATION = "M3x0.5"
M3_THREAD_CLASS = "6H"
HEATER_CLAMP_CORNER_LABELS = (
    "01_BottomSeam",
    "02_BottomFar",
    "03_TopSeam",
    "04_TopFar",
)
# Holes 1+3 and 2+4 share azimuth (and construction plane) within each component.
HEATER_CLAMP_PLANE_GROUPS = (
    ((0, 2), "SeamSide"),
    ((1, 3), "FarSide"),
)
# Base-insulator neck holes (mirror bottom-row azimuth; separate from heater-stack M3).
# Set False while tuning Side_Insulator; base pocket top face is at sleeve base and can
# be mistaken for the side-insulator bottom flange when both components are visible.
BUILD_BASE_INSULATOR = False

# Root-level components owned by this script (removed and rebuilt on each run).
SCRIPT_COMPONENT_NAMES = (
    "Glass_Vial",
    "Metal_Sleeve",
    "Flex_Heater",
    "Bottom_Heater",
    "Side_Insulator",
    "Top_Insulator",
    "Base_Insulator",
)


def load_vial_dims_mm():
    """Load value_cad (mm) from CSV; fall back to embedded constants."""
    dims = dict(VIAL_DIMS_FALLBACK_MM)
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        csv_path = os.path.join(base, "references", "vial_dimensions.csv")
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


def length_converter(design):
    um = design.unitsManager

    def L(mm_val, round_mm=True):
        """Convert mm to Fusion internal length units; round_mm rounds the mm input only."""
        val = float(mm_val)
        if round_mm:
            val = round(val, CAD_MM_DECIMAL_PLACES)
        return um.convert(val, "mm", "internalUnits")

    return L


def new_comp(parent, name):
    occ = parent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = name
    occ.activate()
    return comp, occ


def activate_root(design):
    """Return edit context to the root component after building a child."""
    design.activateRootComponent()


def pt_yz(sketch, L, radius_mm, height_mm):
    """Map (radius, height) mm to sketch coords on the YZ plane (world Z = up)."""
    model = adsk.core.Point3D.create(0, L(radius_mm), L(height_mm))
    return sketch.modelToSketchSpace(model)


def annulus_profile(sketch):
    """Return the ring profile between two concentric circles."""
    for i in range(sketch.profiles.count):
        profile = sketch.profiles.item(i)
        if profile.profileLoops.count == 2:
            return profile
    raise RuntimeError("Annulus profile not found (need two concentric circles).")


def pt_xy_polar(L, radius_mm, angle_rad):
    """XY point from polar coords; radius rounded to mm precision, angle exact (rad)."""
    r_mm = round(float(radius_mm), CAD_MM_DECIMAL_PLACES)
    x_mm = r_mm * math.cos(angle_rad)
    y_mm = r_mm * math.sin(angle_rad)
    return adsk.core.Point3D.create(
        L(x_mm, round_mm=False),
        L(y_mm, round_mm=False),
        0,
    )


def _profile_centroid_radius_mm(profile, um):
    """Polar radius (mm) of a sketch profile centroid."""
    centroid = profile.areaProperties().centroid
    x_mm = um.convert(centroid.x, "internalUnits", "mm")
    y_mm = um.convert(centroid.y, "internalUnits", "mm")
    return math.hypot(x_mm, y_mm)


def gap_sector_profile(sketch, um, r_inner, r_outer, half_angle, feature_name):
    """Return the annular gap wedge between r_inner and r_outer at world -Y."""
    if sketch.profiles.count < 1:
        raise RuntimeError(f"{feature_name}: gap cut profile was not closed.")

    expected_mm2 = 0.5 * (r_outer**2 - r_inner**2) * (2.0 * half_angle)
    mm_per_internal = um.convert(1.0, "internalUnits", "mm")
    target_r = (r_inner + r_outer) / 2.0
    best = None
    best_score = None

    for i in range(sketch.profiles.count):
        profile = sketch.profiles.item(i)
        area_int = abs(profile.areaProperties().area)
        if area_int < 1e-10:
            continue
        area_mm2 = area_int / (mm_per_internal**2)
        r_cent = _profile_centroid_radius_mm(profile, um)
        if r_cent < r_inner - 0.01 or r_cent > r_outer + 0.01:
            continue
        # Prefer annular sector: centroid near mid-wall and area near expected wedge.
        score = abs(r_cent - target_r) + abs(area_mm2 - expected_mm2) * 0.1
        if best is None or score < best_score:
            best = profile
            best_score = score

    if best is None:
        raise RuntimeError(
            f"{feature_name}: annular gap sector profile not found "
            f"(r_inner={r_inner:.2f} mm, r_outer={r_outer:.2f} mm)."
        )
    return best


def cut_radial_gap(
    comp,
    L,
    r_inner,
    r_outer,
    z_height,
    gap_width_mm,
    sketch_name,
    feature_name,
    z_base_mm=0.0,
    gap_half_angle_rad=None,
):
    """Cut a circumferential gap centred on world -Y (wrap seam of flat sheet)."""
    design = adsk.fusion.Design.cast(app.activeProduct)
    um = design.unitsManager

    if gap_half_angle_rad is None:
        r_mid = (r_inner + r_outer) / 2.0
        half_angle = (gap_width_mm / 2.0) / r_mid
    else:
        half_angle = gap_half_angle_rad
    center = -math.pi / 2.0  # world -Y
    a_lo = center - half_angle
    a_hi = center + half_angle
    sweep = a_hi - a_lo

    if z_base_mm == 0.0:
        sketch_plane = comp.xYConstructionPlane
    else:
        plane_in = comp.constructionPlanes.createInput()
        plane_in.setByOffset(
            comp.xYConstructionPlane,
            adsk.core.ValueInput.createByReal(L(z_base_mm)),
        )
        offset_plane = comp.constructionPlanes.add(plane_in)
        offset_plane.name = feature_name + "_BasePlane"
        sketch_plane = offset_plane

    gap_sk = comp.sketches.add(sketch_plane)
    gap_sk.name = sketch_name

    origin = adsk.core.Point3D.create(0, 0, 0)
    lines = gap_sk.sketchCurves.sketchLines
    arcs = gap_sk.sketchCurves.sketchArcs

    o_lo = pt_xy_polar(L, r_outer, a_lo)
    i_lo = pt_xy_polar(L, r_inner, a_lo)

    # Annular sector: both arcs sweep +CCW from a_lo to a_hi; radial sides at lo/hi.
    outer_arc = arcs.addByCenterStartSweep(origin, o_lo, sweep)
    inner_arc = arcs.addByCenterStartSweep(origin, i_lo, sweep)
    lines.addByTwoPoints(outer_arc.endSketchPoint.geometry, inner_arc.endSketchPoint.geometry)
    lines.addByTwoPoints(inner_arc.startSketchPoint.geometry, outer_arc.startSketchPoint.geometry)

    gap_profile = gap_sector_profile(
        gap_sk, um, r_inner, r_outer, half_angle, feature_name
    )

    cut_input = comp.features.extrudeFeatures.createInput(
        gap_profile,
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    # Through body along +Z from sketch plane (full height including margin).
    cut_depth_mm = z_height + 1.0
    cut_input.setDistanceExtent(
        False, adsk.core.ValueInput.createByReal(L(cut_depth_mm))
    )

    bodies = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)]
    if not bodies:
        raise RuntimeError(f"{feature_name}: no solid body to cut.")
    cut_input.participantBodies = bodies

    cut_feat = comp.features.extrudeFeatures.add(cut_input)
    cut_feat.name = feature_name


def compute_heater_layout(dims):
    """Map unfolded flex-heater corners to azimuth angle and Z for M3 clamp holes."""
    body_od = dims["od_glass_body"]
    z_body = dims["height_body_no_neck"]
    z_heater = z_body * FLEX_HEATER_HEIGHT_BODY_FRACTION
    z_sleeve = z_body * SLEEVE_HEIGHT_BODY_FRACTION
    z_sleeve_bottom_ext = z_body * SLEEVE_BOTTOM_BODY_FRACTION_EXT
    z_sleeve_base = -z_sleeve_bottom_ext
    z_sleeve_total = z_sleeve + z_sleeve_bottom_ext

    r_sleeve_inner, r_sleeve_outer = sleeve_radii_mm(body_od)
    r_heater_inner = r_sleeve_outer
    r_heater_outer = r_heater_inner + FLEX_HEATER_THICKNESS_RADIAL_MM
    r_insulator_inner, r_insulator_outer = insulator_radii_mm(r_heater_outer)
    r_mid = (r_heater_inner + r_heater_outer) / 2.0

    # Unfolded wrap width = pi x inner diameter, minus the seam gap.
    # Gap is measured as arc length at mid-wall; scale to inner wrap radius.
    d_heater_inner = 2.0 * r_heater_inner
    gap_arc_inner_mm = FLEX_HEATER_GAP_WIDTH_MM * (r_heater_inner / r_mid)
    wrap_start = -math.pi / 2.0 + (FLEX_HEATER_GAP_WIDTH_MM / 2.0) / r_mid
    wrap_width = math.pi * d_heater_inner - gap_arc_inner_mm

    inset = HEATER_CLAMP_CORNER_INSET_MM
    corners = []
    for s_edge, z_edge in (
        (0.0, 0.0),
        (wrap_width, 0.0),
        (0.0, z_heater),
        (wrap_width, z_heater),
    ):
        s_center = inset if s_edge == 0.0 else wrap_width - inset
        z_center = inset if z_edge == 0.0 else z_heater - inset
        corners.append(
            {
                "theta": wrap_start + s_center / r_heater_inner,
                "z_center": z_center,
            }
        )

    r_hole = (r_sleeve_inner + r_heater_outer) / 2.0
    r_insulator_mid = (r_insulator_inner + r_insulator_outer) / 2.0
    insulator_gap_half_angle = (INSULATOR_GAP_WIDTH_MM / 2.0) / r_insulator_mid
    z_bottom_heater_base = z_sleeve_base - SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM
    z_bottom_heater_height = (
        z_sleeve_bottom_ext + SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM
    )
    z_side_insulator_gap_base = z_sleeve_base
    z_top_insulator_base = z_body * TOP_INSULATOR_Z_BODY_FRACTION_START
    z_top_insulator_top = z_body * TOP_INSULATOR_Z_BODY_FRACTION_END
    z_top_insulator_height = z_top_insulator_top - z_top_insulator_base
    z_top_insulator_ring_base = z_body * TOP_INSULATOR_RING_Z_BODY_FRACTION_START
    z_top_insulator_ring_top = z_body * TOP_INSULATOR_RING_Z_BODY_FRACTION_END
    z_top_insulator_ring_height = (
        z_top_insulator_ring_top - z_top_insulator_ring_base
    )
    r_top_insulator_ring_inner = (
        r_sleeve_outer + TOP_INSULATOR_RING_GAP_FROM_SLEEVE_OD_DIAMETRAL_MM / 2.0
    )
    r_top_insulator_ring_outer = (
        r_insulator_inner - TOP_INSULATOR_RING_GAP_FROM_INSULATOR_ID_RADIAL_MM
    )
    z_top_insulator_ring_m3_center = (
        z_top_insulator_ring_base + z_top_insulator_ring_top
    ) / 2.0
    z_insulator_bottom_band_m3_center = z_sleeve_base / 2.0
    z_bottom_wrap_axial_m3_base = (
        z_sleeve_base - SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM
    )
    z_bottom_heater_axial_m3_height = SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM
    z_side_insulator_axial_m3_base = z_sleeve_base
    z_side_insulator_axial_m3_height = (
        BOTTOM_WRAP_AXIAL_M3_Z_HEIGHT_MM - SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM
    )

    return {
        "z_heater": z_heater,
        "z_sleeve": z_sleeve,
        "z_sleeve_bottom_ext": z_sleeve_bottom_ext,
        "z_sleeve_base": z_sleeve_base,
        "z_sleeve_total": z_sleeve_total,
        "z_bottom_heater_base": z_bottom_heater_base,
        "z_bottom_heater_height": z_bottom_heater_height,
        "z_side_insulator_gap_base": z_side_insulator_gap_base,
        "z_side_insulator_gap_height": z_sleeve_total,
        "z_bottom_heater_wrap_gap_base": z_bottom_heater_base,
        "z_bottom_heater_wrap_gap_height": SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM,
        "z_top_insulator_base": z_top_insulator_base,
        "z_top_insulator_top": z_top_insulator_top,
        "z_top_insulator_height": z_top_insulator_height,
        "z_top_insulator_ring_base": z_top_insulator_ring_base,
        "z_top_insulator_ring_top": z_top_insulator_ring_top,
        "z_top_insulator_ring_height": z_top_insulator_ring_height,
        "r_top_insulator_ring_inner": r_top_insulator_ring_inner,
        "r_top_insulator_ring_outer": r_top_insulator_ring_outer,
        "z_top_insulator_ring_m3_center": z_top_insulator_ring_m3_center,
        "z_insulator_bottom_band_m3_center": z_insulator_bottom_band_m3_center,
        "z_bottom_wrap_axial_m3_base": z_bottom_wrap_axial_m3_base,
        "z_bottom_heater_axial_m3_height": z_bottom_heater_axial_m3_height,
        "z_side_insulator_axial_m3_base": z_side_insulator_axial_m3_base,
        "z_side_insulator_axial_m3_height": z_side_insulator_axial_m3_height,
        "r_heater_inner": r_heater_inner,
        "r_heater_outer": r_heater_outer,
        "r_insulator_inner": r_insulator_inner,
        "r_insulator_outer": r_insulator_outer,
        "insulator_gap_half_angle": insulator_gap_half_angle,
        "r_sleeve_inner": r_sleeve_inner,
        "r_sleeve_outer": r_sleeve_outer,
        "r_hole": r_hole,
        "wrap_width": wrap_width,
        "corners": corners,
    }


def bottom_wrap_axial_m3_thetas_rad():
    """Six azimuths at 60 deg from +X; symmetric about YZ; none on +/-Y."""
    pitch = math.radians(BOTTOM_WRAP_AXIAL_M3_ANGULAR_PITCH_DEG)
    return [i * pitch for i in range(BOTTOM_WRAP_AXIAL_M3_COUNT)]


def cut_insulator_axial_m3_hole(
    comp,
    L,
    theta_rad,
    z_base_mm,
    z_height_mm,
    r_inner,
    r_outer,
    step_prefix,
    band_name,
    label,
    apply_m3_thread=True,
):
    """Single +Z M3 tapped hole through the wrap annulus wall at mid-radius."""
    r_mid = (r_inner + r_outer) / 2.0
    plane = _offset_plane(
        comp,
        L,
        z_base_mm,
        f"{step_prefix}_{band_name}_Axial_M3_Plane_{label}",
    )
    sk = comp.sketches.add(plane)
    sk.name = f"{step_prefix}_{band_name}_Axial_M3_Sketch_{label}"

    center_3d = adsk.core.Point3D.create(
        L(r_mid * math.cos(theta_rad)),
        L(r_mid * math.sin(theta_rad)),
        L(z_base_mm),
    )
    center = sk.modelToSketchSpace(center_3d)
    sk.sketchCurves.sketchCircles.addByCenterRadius(
        center,
        L(M3_TAPPED_HOLE_DIAMETER_MM / 2.0),
    )

    if sk.profiles.count < 1:
        raise RuntimeError(
            f"{step_prefix}_{band_name}_Axial_M3_Hole_{label}: "
            "hole sketch did not produce a profile."
        )

    feature_name = f"{step_prefix}_{band_name}_Axial_M3_Hole_{label}"
    cut_in = comp.features.extrudeFeatures.createInput(
        sk.profiles.item(0),
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    cut_in.setDistanceExtent(
        False,
        adsk.core.ValueInput.createByReal(L(z_height_mm)),
    )
    if comp.bRepBodies.count > 0:
        cut_in.participantBodies = [comp.bRepBodies.item(0)]
    feat = comp.features.extrudeFeatures.add(cut_in)
    feat.name = feature_name
    if apply_m3_thread:
        apply_m3_modeled_thread(comp, feat, feature_name)
    return feat


def add_bottom_wrap_axial_m3_holes(
    comp,
    L,
    z_base_mm,
    z_height_mm,
    step_prefix,
    band_name,
    r_inner,
    r_outer,
):
    """Six +Z M3 tapped holes through the wrap annulus (YZ-symmetric, not on Y)."""
    for i, theta in enumerate(bottom_wrap_axial_m3_thetas_rad()):
        cut_insulator_axial_m3_hole(
            comp,
            L,
            theta,
            z_base_mm,
            z_height_mm,
            r_inner,
            r_outer,
            step_prefix,
            band_name,
            f"{i + 1:02d}",
        )


def insulator_band_m3_thetas_rad():
    """Azimuths for insulator M3 bands: 60 deg pitch, 60 deg gap centred at -Y."""
    gap_half = math.radians(INSULATOR_BAND_M3_ANGULAR_GAP_DEG / 2.0)
    gap_center = -math.pi / 2.0
    gap_end = gap_center + gap_half
    pitch = math.radians(INSULATOR_BAND_M3_ANGULAR_PITCH_DEG)
    return [
        gap_end + (i + 0.5) * pitch for i in range(INSULATOR_BAND_M3_COUNT)
    ]


def cut_insulator_band_m3_hole(
    comp, L, z_center_mm, theta_rad, r_inner, r_outer, step_prefix, band_name, label,
):
    """Single radial M3 tapped hole for an insulator retention band."""
    plane = create_radial_hole_plane(
        comp, theta_rad, f"{step_prefix}_{band_name}_M3_Plane_{label}"
    )
    return cut_clamp_hole_on_plane(
        comp,
        L,
        plane,
        theta_rad,
        z_center_mm,
        r_inner,
        r_outer,
        M3_TAPPED_HOLE_DIAMETER_MM,
        f"{step_prefix}_{band_name}_M3_Hole_{label}",
        apply_m3_thread=True,
    )


def add_insulator_band_m3_holes(
    comp, L, z_center_mm, step_prefix, band_name, r_inner, r_outer,
):
    """Five M3 tapped holes at 60 deg pitch with a 60 deg gap centred at -Y."""
    for i, theta in enumerate(insulator_band_m3_thetas_rad()):
        cut_insulator_band_m3_hole(
            comp,
            L,
            z_center_mm,
            theta,
            r_inner,
            r_outer,
            step_prefix,
            band_name,
            f"{i + 1:02d}",
        )


def add_top_insulator_band_m3_holes(comp, L, layout, step_prefix, r_inner, r_outer):
    """M3 tapped holes through the 75-85% join band.

    Side insulator and top insulator ring only — not the metal sleeve.
    """
    add_insulator_band_m3_holes(
        comp,
        L,
        layout["z_top_insulator_ring_m3_center"],
        step_prefix,
        "JoinBand",
        r_inner,
        r_outer,
    )


def add_insulator_bottom_band_m3_holes(comp, L, layout, step_prefix, r_inner, r_outer):
    """M3 tapped holes through the side-insulator wrap below Z = 0 (vial-hold band)."""
    add_insulator_band_m3_holes(
        comp,
        L,
        layout["z_insulator_bottom_band_m3_center"],
        step_prefix,
        "BottomBand",
        r_inner,
        r_outer,
    )


def create_m3_thread_info(thread_features):
    """ThreadInfo for modeled internal M3x0.5 ISO metric 6H (matches Fusion Thread dialog)."""
    query = thread_features.threadDataQuery
    try:
        return thread_features.createThreadInfo(
            True,
            M3_THREAD_TYPE,
            M3_THREAD_DESIGNATION,
            M3_THREAD_CLASS,
        )
    except Exception:
        return thread_features.createThreadInfo(
            True,
            query.defaultMetricThreadType,
            M3_THREAD_DESIGNATION,
            M3_THREAD_CLASS,
        )


def collect_hole_cylindrical_faces(extrude_feat):
    """Cylindrical B-rep faces created by a hole extrude cut."""
    faces = adsk.core.ObjectCollection.create()
    for i in range(extrude_feat.faces.count):
        face = extrude_feat.faces.item(i)
        if face.geometry.objectType == adsk.core.Cylinder.classType():
            faces.add(face)
    return faces


def apply_m3_modeled_thread(comp, extrude_feat, feature_name):
    """Apply modeled full-length M3x0.5 internal thread to a hole extrude cut."""
    thread_features = comp.features.threadFeatures
    faces = collect_hole_cylindrical_faces(extrude_feat)
    if faces.count < 1:
        app.log(f"{feature_name}: no cylindrical face for M3 thread; skipped.")
        return None

    thread_info = create_m3_thread_info(thread_features)
    thread_input = thread_features.createInput(faces, thread_info)
    thread_input.isModeled = True
    thread_input.isFullLength = True

    try:
        thread_feat = thread_features.add(thread_input)
        thread_feat.name = f"{feature_name}_M3_Thread"
        return thread_feat
    except Exception:
        app.log(
            f"{feature_name}: M3 thread failed:\n{traceback.format_exc()}"
        )
        return None


def create_radial_hole_plane(comp, theta_rad, name):
    """Vertical plane at azimuth theta; extrude normal is radial (perpendicular to Z)."""
    plane_in = comp.constructionPlanes.createInput()
    plane_in.setByAngle(
        comp.zConstructionAxis,
        adsk.core.ValueInput.createByString(
            f"{math.degrees(theta_rad - math.pi / 2.0)} deg"
        ),
        comp.xZConstructionPlane,
    )
    plane = comp.constructionPlanes.add(plane_in)
    plane.name = name
    return plane


def cut_clamp_hole_on_plane(
    comp,
    L,
    work_plane,
    theta_rad,
    z_center_mm,
    r_inner,
    r_outer,
    clearance_diameter_mm,
    feature_name,
    participant_bodies=None,
    apply_m3_thread=False,
):
    """Circular hole sketch on a radial plane + symmetric cut through the wall."""
    wall_mm = r_outer - r_inner
    r_center_mm = (r_inner + r_outer) / 2.0
    half_depth_mm = wall_mm / 2.0 + 1.0

    sk = comp.sketches.add(work_plane)
    sk.name = feature_name + "_Sketch"

    model_center = adsk.core.Point3D.create(
        L(r_center_mm * math.cos(theta_rad)),
        L(r_center_mm * math.sin(theta_rad)),
        L(z_center_mm),
    )
    center = sk.modelToSketchSpace(model_center)
    sk.sketchCurves.sketchCircles.addByCenterRadius(
        center,
        L(clearance_diameter_mm / 2.0),
    )

    if sk.profiles.count < 1:
        raise RuntimeError(f"{feature_name}: hole sketch did not produce a profile.")

    cut_in = comp.features.extrudeFeatures.createInput(
        sk.profiles.item(0),
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    cut_in.setSymmetricExtent(
        adsk.core.ValueInput.createByReal(L(half_depth_mm)),
        False,
    )
    if participant_bodies is None:
        bodies = [
            comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)
        ]
        if bodies:
            cut_in.participantBodies = bodies
    else:
        cut_in.participantBodies = participant_bodies
    feat = comp.features.extrudeFeatures.add(cut_in)
    feat.name = feature_name
    if apply_m3_thread:
        apply_m3_modeled_thread(comp, feat, feature_name)
    return feat


def cut_m3_on_plane(
    comp,
    L,
    work_plane,
    theta_rad,
    z_center_mm,
    r_inner,
    r_outer,
    feature_name,
):
    """M3 tapped hole (modeled thread) through the wall."""
    return cut_clamp_hole_on_plane(
        comp,
        L,
        work_plane,
        theta_rad,
        z_center_mm,
        r_inner,
        r_outer,
        M3_TAPPED_HOLE_DIAMETER_MM,
        feature_name,
        apply_m3_thread=True,
    )


def cut_m4_on_plane(
    comp,
    L,
    work_plane,
    theta_rad,
    z_center_mm,
    r_inner,
    r_outer,
    feature_name,
):
    """Deprecated alias — use cut_m3_on_plane (modeled M3 thread)."""
    return cut_m3_on_plane(
        comp, L, work_plane, theta_rad, z_center_mm, r_inner, r_outer, feature_name
    )


def add_heater_clamp_holes(
    comp,
    L,
    layout,
    step_prefix,
    r_inner,
    r_outer,
    z_exclude_mm=None,
    apply_m3_thread=False,
):
    """Four M3 holes; two shared construction planes per component."""
    z_ex_lo, z_ex_hi = (None, None)
    if z_exclude_mm is not None:
        z_ex_lo, z_ex_hi = z_exclude_mm

    hole_diameter_mm = (
        M3_TAPPED_HOLE_DIAMETER_MM if apply_m3_thread
        else HEATER_CLAMP_CLEARANCE_DIAMETER_MM
    )

    for indices, side_name in HEATER_CLAMP_PLANE_GROUPS:
        theta = layout["corners"][indices[0]]["theta"]
        plane = create_radial_hole_plane(
            comp, theta, f"{step_prefix}_M3_Plane_{side_name}"
        )
        for idx in indices:
            corner = layout["corners"][idx]
            z_center = corner["z_center"]
            if (
                z_ex_lo is not None
                and z_ex_hi is not None
                and z_ex_lo <= z_center <= z_ex_hi
            ):
                continue
            label = HEATER_CLAMP_CORNER_LABELS[idx]
            cut_clamp_hole_on_plane(
                comp,
                L,
                plane,
                theta,
                z_center,
                r_inner,
                r_outer,
                hole_diameter_mm,
                f"{step_prefix}_M3_Hole_{label}",
                apply_m3_thread=apply_m3_thread,
            )


def sleeve_radii_mm(body_od):
    """Inner / outer radii (mm) of the metal sleeve."""
    sleeve_id = body_od + SLEEVE_ID_EXTRA_DIAMETRAL_MM
    r_inner = sleeve_id / 2.0
    r_outer = r_inner + SLEEVE_WALL_THICKNESS_RADIAL_MM
    return r_inner, r_outer


def insulator_radii_mm(r_heater_outer):
    """Inner / outer radii (mm) of the insulator annulus."""
    insulator_id = 2.0 * r_heater_outer + INSULATOR_ID_EXTRA_DIAMETRAL_MM
    r_inner = insulator_id / 2.0
    r_outer = r_inner + INSULATOR_WALL_THICKNESS_RADIAL_MM
    return r_inner, r_outer


def side_insulator_vial_hold_radius_mm(body_od):
    """Inner radius (mm) for side-insulator vial support: OD = glass body OD - 4 mm."""
    hold_od = body_od - SIDE_INSULATOR_VIAL_HOLD_OD_REDUCTION_MM
    if hold_od <= 0:
        raise RuntimeError(
            "Side insulator vial-hold diameter must be positive "
            f"(glass OD {body_od} mm, reduction "
            f"{SIDE_INSULATOR_VIAL_HOLD_OD_REDUCTION_MM} mm)."
        )
    return hold_od / 2.0


def add_bottom_heater_lower_wrap_wall(comp, L, layout, r_inner, r_outer, step_prefix):
    """Join wrap annulus (insulator ID/OD) from -10% - 5 mm to -10% body."""
    z_bottom = layout["z_sleeve_base"] - SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM

    lower_plane = _offset_plane(
        comp,
        L,
        z_bottom,
        f"{step_prefix}_Bottom_Heater_Lower_Wrap_Plane",
    )

    sk = comp.sketches.add(lower_plane)
    sk.name = f"{step_prefix}_Bottom_Heater_Lower_Wrap_Section"

    origin = adsk.core.Point3D.create(0, 0, 0)
    circles = sk.sketchCurves.sketchCircles
    circles.addByCenterRadius(origin, L(r_outer))
    circles.addByCenterRadius(origin, L(r_inner))
    profile = annulus_profile(sk)

    ext_in = comp.features.extrudeFeatures.createInput(
        profile,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )
    ext_in.setDistanceExtent(
        False,
        adsk.core.ValueInput.createByReal(L(SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM)),
    )
    feat = comp.features.extrudeFeatures.add(ext_in)
    feat.name = f"{step_prefix}_Bottom_Heater_Lower_Wrap_Extrude"
    app.log(
        f"{step_prefix}: bottom heater lower wrap Z span "
        f"{z_bottom:.2f} to {layout['z_sleeve_base']:.2f} mm "
        f"(wrap annulus ID/OD)."
    )


def add_bottom_heater_bottom_flange(comp, L, dims, layout, r_flange_outer, base_plane, step_prefix):
    """Join vial-hold floor annulus: ID = vial OD - 4 mm, OD = side-insulator ID."""
    z_base = layout["z_sleeve_base"]
    r_inner = side_insulator_vial_hold_radius_mm(dims["od_glass_body"])

    if r_inner >= r_flange_outer:
        raise RuntimeError(
            f"{step_prefix}: bottom heater bottom flange inner radius must be "
            f"smaller than outer (inner {r_inner:.2f} mm, outer {r_flange_outer:.2f} mm)."
        )

    sk = comp.sketches.add(base_plane)
    sk.name = f"{step_prefix}_Bottom_Heater_Bottom_Flange_Section"

    origin = adsk.core.Point3D.create(0, 0, 0)
    circles = sk.sketchCurves.sketchCircles
    circles.addByCenterRadius(origin, L(r_flange_outer))
    circles.addByCenterRadius(origin, L(r_inner))
    profile = annulus_profile(sk)

    ext_in = comp.features.extrudeFeatures.createInput(
        profile,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )
    # Negative distance from the sleeve-base plane extrudes -Z.
    ext_in.setDistanceExtent(
        False,
        adsk.core.ValueInput.createByReal(
            L(-SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM)
        ),
    )
    feat = comp.features.extrudeFeatures.add(ext_in)
    feat.name = f"{step_prefix}_Bottom_Heater_Bottom_Flange_Extrude"
    app.log(
        f"{step_prefix}: bottom heater bottom flange Z span "
        f"{z_base:.2f} to "
        f"{z_base - SIDE_INSULATOR_BOTTOM_FLANGE_HEIGHT_MM:.2f} mm; "
        f"OD {2.0 * r_flange_outer:.2f} mm (side-insulator ID)."
    )


def add_bottom_heater_vial_neck(comp, L, dims, layout, base_plane, step_prefix, new_body=False):
    """Join vial neck annulus from sleeve base (+Z to XY); spans 0 to -10% body."""
    z_base = layout["z_sleeve_base"]
    z_neck_height = layout["z_sleeve_bottom_ext"]
    r_inner = side_insulator_vial_hold_radius_mm(dims["od_glass_body"])
    r_outer = r_inner + SIDE_INSULATOR_VIAL_NECK_WALL_THICKNESS_RADIAL_MM

    sk = comp.sketches.add(base_plane)
    sk.name = f"{step_prefix}_Bottom_Heater_Vial_Neck_Section"

    origin = adsk.core.Point3D.create(0, 0, 0)
    circles = sk.sketchCurves.sketchCircles
    circles.addByCenterRadius(origin, L(r_outer))
    circles.addByCenterRadius(origin, L(r_inner))
    profile = annulus_profile(sk)

    op = (
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation
        if new_body
        else adsk.fusion.FeatureOperations.JoinFeatureOperation
    )
    ext_in = comp.features.extrudeFeatures.createInput(profile, op)
    ext_in.setDistanceExtent(
        False,
        adsk.core.ValueInput.createByReal(L(z_neck_height)),
    )
    feat = comp.features.extrudeFeatures.add(ext_in)
    feat.name = f"{step_prefix}_Bottom_Heater_Vial_Neck_Extrude"
    app.log(
        f"{step_prefix}: bottom heater vial neck Z span "
        f"{z_base:.2f} to {z_base + z_neck_height:.2f} mm; "
        f"ID {dims['od_glass_body'] - SIDE_INSULATOR_VIAL_HOLD_OD_REDUCTION_MM:.2f} mm, "
        f"wall {SIDE_INSULATOR_VIAL_NECK_WALL_THICKNESS_RADIAL_MM:.2f} mm."
    )


def add_bottom_heater_vial_neck_inner_fillet(comp, L, dims, layout, step_prefix):
    """Fillet inner bore at vial-neck bottom: Z = sleeve base (-10% body) - 0.5 cm."""
    if comp.bRepBodies.count < 1:
        raise RuntimeError(
            f"{step_prefix}: bottom heater body not found for vial-neck inner fillet."
        )

    z_fillet = (
        layout["z_sleeve_base"] - SIDE_INSULATOR_VIAL_NECK_INNER_FILLET_Z_OFFSET_MM
    )
    r_inner = side_insulator_vial_hold_radius_mm(dims["od_glass_body"])
    body = comp.bRepBodies.item(0)
    edges = collect_circular_edges_at_z(body, L, z_fillet, r_inner)
    apply_constant_fillet(
        comp,
        edges,
        SIDE_INSULATOR_VIAL_NECK_INNER_FILLET_MM,
        L,
        f"{step_prefix}_Bottom_Heater_Vial_Neck_Inner_Fillet",
    )


def insulator_gap_clamp_clearance_mm(layout, gap_width_mm, r_inner, r_outer):
    """Arc clearance (mm) from gap edge to nearest seam-side M3 clamp hole."""
    r_mid = (r_inner + r_outer) / 2.0
    gap_half_angle = (gap_width_mm / 2.0) / r_mid
    gap_edge_rad = -math.pi / 2.0 + gap_half_angle
    seam_theta = layout["corners"][0]["theta"]
    arc_to_hole_center = (seam_theta - gap_edge_rad) * r_mid
    hole_radius = HEATER_CLAMP_CLEARANCE_DIAMETER_MM / 2.0
    return arc_to_hole_center - hole_radius


def base_insulator_hole_radius_mm(body_od):
    """Centre-hole radius (mm): glass body OD minus diametral reduction."""
    hole_od = body_od - BASE_INSULATOR_HOLE_OD_REDUCTION_MM
    if hole_od <= 0:
        raise RuntimeError(
            "Base insulator hole diameter must be positive "
            f"(glass OD {body_od} mm, reduction {BASE_INSULATOR_HOLE_OD_REDUCTION_MM} mm)."
        )
    return hole_od / 2.0


def base_neck_radii_mm(r_insulator_outer):
    """Inner / outer radii (mm) of the base-insulator neck collar."""
    r_inner = r_insulator_outer + BASE_INSULATOR_NECK_RELAX_GAP_DIAMETRAL_MM / 2.0
    r_outer = r_inner + BASE_INSULATOR_NECK_WALL_THICKNESS_RADIAL_MM
    return r_inner, r_outer


def base_neck_bottom_hole_specs(layout):
    """Bottom-row M3 clamp holes to mirror on the base-insulator neck."""
    return layout["corners"][0]["z_center"], (
        ("M3_01_BottomSeam", layout["corners"][0]["theta"]),
        ("M3_02_BottomFar", layout["corners"][1]["theta"]),
    )


def add_base_neck_bottom_holes(comp, L, layout, step_prefix, r_inner, r_outer):
    """Two neck M3 tapped holes aligned with bottom clamp holes on the wrap insulator."""
    z_center, hole_specs = base_neck_bottom_hole_specs(layout)
    for label, theta in hole_specs:
        plane = create_radial_hole_plane(
            comp, theta, f"{step_prefix}_Neck_Hole_Plane_{label}"
        )
        cut_m3_on_plane(
            comp,
            L,
            plane,
            theta,
            z_center,
            r_inner,
            r_outer,
            f"{step_prefix}_Neck_Hole_{label}",
        )


def base_peripheral_hole_radius_mm(r_insulator_outer):
    """Mid-radius (mm) between neck OD and base insulator OD."""
    _, r_neck_outer = base_neck_radii_mm(r_insulator_outer)
    r_base_outer = BASE_INSULATOR_OD_MM / 2.0
    return (r_neck_outer + r_base_outer) / 2.0


def add_base_peripheral_holes(comp, L, layout, top_plane, z_top_mm, step_prefix):
    """Evenly spaced vertical holes through the base disk (-Z depth)."""
    r_hole = base_peripheral_hole_radius_mm(layout["r_insulator_outer"])
    count = BASE_INSULATOR_PERIPHERAL_HOLE_COUNT

    sk = comp.sketches.add(top_plane)
    sk.name = f"{step_prefix}_Base_Peripheral_Holes_Sketch"

    for index in range(count):
        theta = 2.0 * math.pi * index / count
        model_center = adsk.core.Point3D.create(
            L(r_hole * math.cos(theta)),
            L(r_hole * math.sin(theta)),
            L(z_top_mm),
        )
        center = sk.modelToSketchSpace(model_center)
        sk.sketchCurves.sketchCircles.addByCenterRadius(
            center,
            L(M3_TAPPED_HOLE_DIAMETER_MM / 2.0),
        )

    if sk.profiles.count < 1:
        raise RuntimeError(f"{step_prefix}: base peripheral hole sketch has no profiles.")

    profiles = adsk.core.ObjectCollection.create()
    for i in range(sk.profiles.count):
        profiles.add(sk.profiles.item(i))

    cut_in = comp.features.extrudeFeatures.createInput(
        profiles,
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    depth = adsk.fusion.DistanceExtentDefinition.create(
        adsk.core.ValueInput.createByReal(L(BASE_INSULATOR_HEIGHT_MM))
    )
    cut_in.setOneSideExtent(
        depth,
        adsk.fusion.ExtentDirections.NegativeExtentDirection,
    )
    cut_feat = comp.features.extrudeFeatures.add(cut_in)
    cut_feat.name = f"{step_prefix}_Base_Peripheral_Holes"
    apply_m3_modeled_thread(comp, cut_feat, cut_feat.name)


def add_base_peripheral_pockets(comp, L, layout, top_plane, z_top_mm, step_prefix):
    """Six circular pockets at the peripheral hole ring (top face, -Z depth)."""
    r_center = base_peripheral_hole_radius_mm(layout["r_insulator_outer"])
    count = BASE_INSULATOR_PERIPHERAL_HOLE_COUNT

    sk = comp.sketches.add(top_plane)
    sk.name = f"{step_prefix}_Base_Peripheral_Pockets_Sketch"

    for index in range(count):
        theta = 2.0 * math.pi * index / count
        model_center = adsk.core.Point3D.create(
            L(r_center * math.cos(theta)),
            L(r_center * math.sin(theta)),
            L(z_top_mm),
        )
        center = sk.modelToSketchSpace(model_center)
        sk.sketchCurves.sketchCircles.addByCenterRadius(
            center,
            L(BASE_INSULATOR_PERIPHERAL_POCKET_DIAMETER_MM / 2.0),
        )

    if sk.profiles.count < 1:
        raise RuntimeError(f"{step_prefix}: base peripheral pocket sketch has no profiles.")

    profiles = adsk.core.ObjectCollection.create()
    for i in range(sk.profiles.count):
        profiles.add(sk.profiles.item(i))

    cut_in = comp.features.extrudeFeatures.createInput(
        profiles,
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    depth = adsk.fusion.DistanceExtentDefinition.create(
        adsk.core.ValueInput.createByReal(L(BASE_INSULATOR_PERIPHERAL_POCKET_DEPTH_MM))
    )
    cut_in.setOneSideExtent(
        depth,
        adsk.fusion.ExtentDirections.NegativeExtentDirection,
    )
    cut_feat = comp.features.extrudeFeatures.add(cut_in)
    cut_feat.name = f"{step_prefix}_Base_Peripheral_Pockets"


def vial_neck_outer_radius_mm(body_od):
    """Outer radius (mm) of the centre vial collar on the base insulator."""
    return (
        base_insulator_hole_radius_mm(body_od)
        + BASE_INSULATOR_VIAL_NECK_WALL_THICKNESS_RADIAL_MM
    )


def add_base_vial_neck(comp, L, dims, top_plane, step_prefix, z_height_mm):
    """Short centre collar (+Z) to hold the glass vial; ID matches base centre hole."""
    r_inner = base_insulator_hole_radius_mm(dims["od_glass_body"])
    r_outer = vial_neck_outer_radius_mm(dims["od_glass_body"])
    z_height = z_height_mm

    sk = comp.sketches.add(top_plane)
    sk.name = f"{step_prefix}_Vial_Neck_Section"

    origin = adsk.core.Point3D.create(0, 0, 0)
    circles = sk.sketchCurves.sketchCircles
    circles.addByCenterRadius(origin, L(r_outer))
    circles.addByCenterRadius(origin, L(r_inner))
    profile = annulus_profile(sk)

    ext_in = comp.features.extrudeFeatures.createInput(
        profile,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )
    ext_in.setDistanceExtent(False, adsk.core.ValueInput.createByReal(L(z_height)))
    feat = comp.features.extrudeFeatures.add(ext_in)
    feat.name = f"{step_prefix}_Vial_Neck_Extrude"


def add_base_bottom_insulator_pocket(comp, L, r_neck_outer, z_bottom_mm, step_prefix):
    """Circular cut from the base bottom face (+Z into disk, insulator-neck OD)."""
    sk = comp.sketches.add(
        _offset_plane(comp, L, z_bottom_mm, f"{step_prefix}_BottomPlane")
    )
    sk.name = f"{step_prefix}_Bottom_Insulator_Pocket_Sketch"

    origin = adsk.core.Point3D.create(0, 0, 0)
    sk.sketchCurves.sketchCircles.addByCenterRadius(origin, L(r_neck_outer))

    if sk.profiles.count < 1:
        raise RuntimeError(f"{step_prefix}: bottom insulator pocket sketch has no profile.")

    cut_in = comp.features.extrudeFeatures.createInput(
        sk.profiles.item(0),
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    depth = adsk.fusion.DistanceExtentDefinition.create(
        adsk.core.ValueInput.createByReal(L(BASE_INSULATOR_BOTTOM_POCKET_DEPTH_MM))
    )
    cut_in.setOneSideExtent(
        depth,
        adsk.fusion.ExtentDirections.PositiveExtentDirection,
    )
    cut_feat = comp.features.extrudeFeatures.add(cut_in)
    cut_feat.name = f"{step_prefix}_Bottom_Insulator_Pocket"


def _offset_plane(comp, L, z_mm, name):
    """XY plane offset to world Z = z_mm."""
    plane_in = comp.constructionPlanes.createInput()
    plane_in.setByOffset(
        comp.xYConstructionPlane,
        adsk.core.ValueInput.createByReal(L(z_mm)),
    )
    plane = comp.constructionPlanes.add(plane_in)
    plane.name = name
    return plane


def _edge_mean_z(edge):
    """Representative Z (internal units) for edge height filtering."""
    geometry = edge.geometry
    circle = adsk.core.Circle3D.cast(geometry)
    if circle:
        return circle.center.z
    arc = adsk.core.Arc3D.cast(geometry)
    if arc:
        return arc.center.z

    success, start, end = edge.evaluator.getEndPoints()
    if success and start and end:
        return (start.z + end.z) / 2.0
    return edge.pointOnEdge.z


def _edge_circular_radius(edge):
    """Radius (internal units) for circular or arc edges; None otherwise."""
    geometry = edge.geometry
    circle = adsk.core.Circle3D.cast(geometry)
    if circle:
        return circle.radius
    arc = adsk.core.Arc3D.cast(geometry)
    if arc:
        return arc.radius
    return None


def collect_circular_edges_at_z(
    body,
    L,
    z_mm,
    radius_mm,
    z_tol_mm=0.2,
    r_tol_mm=0.2,
):
    """Circular / arc edges whose mean Z and radius match the targets."""
    z_lo = L(z_mm) - L(z_tol_mm)
    z_hi = L(z_mm) + L(z_tol_mm)
    r_lo = L(radius_mm) - L(r_tol_mm)
    r_hi = L(radius_mm) + L(r_tol_mm)
    edges = []
    for index in range(body.edges.count):
        edge = body.edges.item(index)
        radius = _edge_circular_radius(edge)
        if radius is None or radius < r_lo or radius > r_hi:
            continue
        z_mean = _edge_mean_z(edge)
        if z_lo <= z_mean <= z_hi:
            edges.append(edge)
    return edges


def apply_constant_fillet(comp, edges, radius_mm, L, feature_name):
    """Constant-radius fillet on the given edges; skip when empty or Fusion rejects."""
    if not edges:
        app.log(f"{feature_name}: no edges selected; fillet skipped.")
        return None

    edge_collection = adsk.core.ObjectCollection.create()
    for edge in edges:
        edge_collection.add(edge)

    fillet_input = comp.features.filletFeatures.createInput()
    fillet_input.edgeSetInputs.addConstantRadiusEdgeSet(
        edge_collection,
        adsk.core.ValueInput.createByReal(L(radius_mm)),
        True,
    )
    try:
        fillet = comp.features.filletFeatures.add(fillet_input)
    except Exception:
        app.log(
            f"{feature_name}: fillet ({radius_mm:.2f} mm on {len(edges)} edges) "
            f"failed:\n{traceback.format_exc()}"
        )
        return None

    fillet.name = feature_name
    return fillet


def add_base_insulator_fillets(
    comp,
    L,
    dims,
    z_top_mm,
    r_neck_inner,
    r_neck_outer,
    step_prefix,
):
    """Fillet pocket floors and collar junctions on the base insulator."""
    if comp.bRepBodies.count < 1:
        raise RuntimeError(f"{step_prefix}: base insulator body not found for fillets.")

    body = comp.bRepBodies.item(0)
    body_od = dims["od_glass_body"]
    r_vial_inner = base_insulator_hole_radius_mm(body_od)
    r_vial_outer = vial_neck_outer_radius_mm(body_od)
    z_bottom = z_top_mm - BASE_INSULATOR_HEIGHT_MM

    pocket_radius = BASE_INSULATOR_PERIPHERAL_POCKET_DIAMETER_MM / 2.0
    z_peripheral_floor = z_top_mm - BASE_INSULATOR_PERIPHERAL_POCKET_DEPTH_MM
    z_bottom_pocket_floor = z_bottom + BASE_INSULATOR_BOTTOM_POCKET_DEPTH_MM

    pocket_edges = collect_circular_edges_at_z(
        body, L, z_peripheral_floor, pocket_radius
    )
    pocket_edges.extend(
        collect_circular_edges_at_z(
            body, L, z_bottom_pocket_floor, r_neck_outer
        )
    )
    apply_constant_fillet(
        comp,
        pocket_edges,
        BASE_INSULATOR_POCKET_FILLET_MM,
        L,
        f"{step_prefix}_Base_Pocket_Fillets",
    )

    body = comp.bRepBodies.item(0)
    neck_collar_edges = []
    for radius_mm in (r_neck_inner, r_neck_outer):
        neck_collar_edges.extend(
            collect_circular_edges_at_z(body, L, z_top_mm, radius_mm)
        )
    apply_constant_fillet(
        comp,
        neck_collar_edges,
        BASE_INSULATOR_NECK_COLLAR_FILLET_MM,
        L,
        f"{step_prefix}_Base_Neck_Collar_Fillets",
    )

    body = comp.bRepBodies.item(0)
    vial_collar_edges = []
    for radius_mm in (r_vial_inner, r_vial_outer):
        vial_collar_edges.extend(
            collect_circular_edges_at_z(body, L, z_top_mm, radius_mm)
        )
    apply_constant_fillet(
        comp,
        vial_collar_edges,
        BASE_INSULATOR_VIAL_COLLAR_FILLET_MM,
        L,
        f"{step_prefix}_Base_Vial_Collar_Fillets",
    )


def delete_script_components(parent, names):
    """Remove existing script-owned component occurrences before rebuilding."""
    names_set = set(names)
    for i in range(parent.occurrences.count - 1, -1, -1):
        occ = parent.occurrences.item(i)
        if occ.component.name in names_set:
            occ.deleteMe()


def run(_context: str):
    try:
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            raise RuntimeError("Open or create a Fusion design before running this script.")

        root = design.rootComponent
        delete_script_components(root, SCRIPT_COMPONENT_NAMES)
        dims = load_vial_dims_mm()
        layout = compute_heater_layout(dims)
        create_glass_vial(design, root, dims)
        create_metal_sleeve(design, root, dims, layout)
        create_flex_heater(design, root, dims, layout)
        create_bottom_heater(design, root, dims, layout)
        create_insulator(design, root, dims, layout)
        create_top_insulator(design, root, dims, layout)
        if BUILD_BASE_INSULATOR:
            create_base_insulator(design, root, dims, layout)
        activate_root(design)
        built = (
            "Glass vial, metal sleeve, flex heater, Bottom_Heater, Side_Insulator, and "
            "Top_Insulator created (previous versions replaced)."
        )
        if BUILD_BASE_INSULATOR:
            built = (
                "Glass vial, metal sleeve, flex heater, Bottom_Heater, Side_Insulator, "
                "Top_Insulator, and Base_Insulator created "
                "(previous versions replaced)."
            )
        ui.messageBox(
            f"{built}\n"
            "Bottom on XY plane, axis +Z.\n"
            "Dimensions sourced from references/vial_dimensions.csv."
        )
    except Exception:
        app.log(f"Failed:\n{traceback.format_exc()}")
        if ui:
            ui.messageBox(f"Script failed:\n{traceback.format_exc()}")


def create_glass_vial(design, root, dims):
    """Build a hollow borosilicate vial revolved about the world Z axis."""
    L = length_converter(design)

    r_body = dims["od_glass_body"] / 2.0
    r_open = dims["id_vial_opening"] / 2.0
    r_neck = dims["top_rim_od"] / 2.0

    z_body_top = dims["height_body_no_neck"]
    z_total = dims["height_total_with_neck"]
    z_bottom_inner = BOTTOM_GLASS_THICKNESS_MM

    vial_comp, _vial_occ = new_comp(root, "Glass_Vial")

    profile_sk = vial_comp.sketches.add(vial_comp.yZConstructionPlane)
    profile_sk.name = "01_Vial_Wall_Profile"

    lines = profile_sk.sketchCurves.sketchLines
    axis_line = lines.addByTwoPoints(
        pt_yz(profile_sk, L, 0, 0),
        pt_yz(profile_sk, L, 0, z_total),
    )
    axis_line.isConstruction = True

    p_outer_bot = pt_yz(profile_sk, L, r_body, 0)
    p_outer_body_top = pt_yz(profile_sk, L, r_body, z_body_top)
    p_outer_neck_base = pt_yz(profile_sk, L, r_neck, z_body_top)
    p_outer_top = pt_yz(profile_sk, L, r_neck, z_total)
    p_inner_top = pt_yz(profile_sk, L, r_open, z_total)
    p_inner_bottom = pt_yz(profile_sk, L, r_open, z_bottom_inner)

    lines.addByTwoPoints(p_outer_bot, p_outer_body_top)
    lines.addByTwoPoints(p_outer_body_top, p_outer_neck_base)
    lines.addByTwoPoints(p_outer_neck_base, p_outer_top)
    lines.addByTwoPoints(p_outer_top, p_inner_top)
    lines.addByTwoPoints(p_inner_top, p_inner_bottom)
    lines.addByTwoPoints(p_inner_bottom, p_outer_bot)

    if profile_sk.profiles.count < 1:
        raise RuntimeError("Vial wall profile did not produce a closed region.")

    profile = profile_sk.profiles.item(0)

    rev_input = vial_comp.features.revolveFeatures.createInput(
        profile,
        axis_line,
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    rev_input.setAngleExtent(
        False, adsk.core.ValueInput.createByString("360 deg")
    )
    revolve_feat = vial_comp.features.revolveFeatures.add(rev_input)
    revolve_feat.name = "02_Vial_Revolve"

    body = revolve_feat.bodies.item(0)
    body.name = "Glass_Vial_Body"
    apply_glass_appearance(body)


def create_metal_sleeve(design, root, dims, layout):
    """Cylindrical metal sleeve around the glass body (concentric, axis +Z)."""
    L = length_converter(design)

    z_sleeve = layout["z_sleeve"]
    z_bottom_ext = layout["z_sleeve_bottom_ext"]
    z_sleeve_total = layout["z_sleeve_total"]

    r_inner, r_outer = layout["r_sleeve_inner"], layout["r_sleeve_outer"]

    sleeve_comp, _sleeve_occ = new_comp(root, "Metal_Sleeve")

    section_sk = sleeve_comp.sketches.add(sleeve_comp.xYConstructionPlane)
    section_sk.name = "03_Metal_Sleeve_Section"

    origin = adsk.core.Point3D.create(0, 0, 0)
    circles = section_sk.sketchCurves.sketchCircles
    circles.addByCenterRadius(origin, L(r_outer))
    circles.addByCenterRadius(origin, L(r_inner))

    profile = annulus_profile(section_sk)

    ext_input = sleeve_comp.features.extrudeFeatures.createInput(
        profile,
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(L(z_sleeve)))
    extrude_feat = sleeve_comp.features.extrudeFeatures.add(ext_input)
    extrude_feat.name = "04_Metal_Sleeve_Extrude"

    bottom_ext_in = sleeve_comp.features.extrudeFeatures.createInput(
        profile,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )
    bottom_extent = adsk.fusion.DistanceExtentDefinition.create(
        adsk.core.ValueInput.createByReal(L(z_bottom_ext))
    )
    bottom_ext_in.setOneSideExtent(
        bottom_extent,
        adsk.fusion.ExtentDirections.NegativeExtentDirection,
    )
    bottom_feat = sleeve_comp.features.extrudeFeatures.add(bottom_ext_in)
    bottom_feat.name = "05_Metal_Sleeve_Bottom_Extension"

    add_heater_clamp_holes(
        sleeve_comp,
        L,
        layout,
        "06",
        layout["r_sleeve_inner"],
        layout["r_sleeve_outer"],
        z_exclude_mm=(
            layout["z_top_insulator_ring_base"],
            layout["z_top_insulator_ring_top"],
        ),
        apply_m3_thread=False,
    )

    cut_radial_gap(
        sleeve_comp,
        L,
        r_inner,
        r_outer,
        z_sleeve_total,
        METAL_SLEEVE_GAP_WIDTH_MM,
        "07_Metal_Sleeve_Gap_Cut_Profile",
        "07_Metal_Sleeve_Gap_Cut",
        z_base_mm=-z_bottom_ext,
    )

    body = extrude_feat.bodies.item(0)
    body.name = "Metal_Sleeve_Body"
    apply_metal_appearance(body)
    return sleeve_comp, _sleeve_occ


def create_flex_heater(design, root, dims, layout):
    """Flex heater annulus on the metal sleeve OD (Z = 0 to 75% body height)."""
    L = length_converter(design)

    z_heater = layout["z_heater"]
    r_inner = layout["r_heater_inner"]
    r_outer = layout["r_heater_outer"]

    heater_comp, _heater_occ = new_comp(root, "Flex_Heater")

    section_sk = heater_comp.sketches.add(heater_comp.xYConstructionPlane)
    section_sk.name = "05_Flex_Heater_Section"

    origin = adsk.core.Point3D.create(0, 0, 0)
    circles = section_sk.sketchCurves.sketchCircles
    circles.addByCenterRadius(origin, L(r_outer))
    circles.addByCenterRadius(origin, L(r_inner))

    profile = annulus_profile(section_sk)

    ext_input = heater_comp.features.extrudeFeatures.createInput(
        profile,
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(L(z_heater)))
    extrude_feat = heater_comp.features.extrudeFeatures.add(ext_input)
    extrude_feat.name = "06_Flex_Heater_Extrude"

    cut_radial_gap(
        heater_comp,
        L,
        r_inner,
        r_outer,
        z_heater,
        FLEX_HEATER_GAP_WIDTH_MM,
        "07_Flex_Heater_Gap_Cut_Profile",
        "07_Flex_Heater_Gap_Cut",
    )

    add_heater_clamp_holes(
        heater_comp, L, layout, "08",
        layout["r_heater_inner"], layout["r_heater_outer"],
        apply_m3_thread=False,
    )

    body = extrude_feat.bodies.item(0)
    body.name = "Flex_Heater_Body"
    apply_flex_heater_appearance(body)
    return heater_comp, _heater_occ


def create_bottom_heater(design, root, dims, layout):
    """Vial hold below Z = 0 plus 5 mm wrap annulus from -10% - 5 mm to -10% body."""
    L = length_converter(design)

    z_base = layout["z_sleeve_base"]
    r_insulator_inner = layout["r_insulator_inner"]
    r_insulator_outer = layout["r_insulator_outer"]

    bottom_comp, _bottom_occ = new_comp(root, "Bottom_Heater")

    base_plane = _offset_plane(
        bottom_comp,
        L,
        z_base,
        "09_Bottom_Heater_BasePlane",
    )

    add_bottom_heater_vial_neck(
        bottom_comp,
        L,
        dims,
        layout,
        base_plane,
        "10",
        new_body=True,
    )

    add_bottom_heater_bottom_flange(
        bottom_comp,
        L,
        dims,
        layout,
        r_insulator_inner,
        base_plane,
        "11",
    )

    add_bottom_heater_lower_wrap_wall(
        bottom_comp,
        L,
        layout,
        r_insulator_inner,
        r_insulator_outer,
        "12",
    )

    add_bottom_wrap_axial_m3_holes(
        bottom_comp,
        L,
        layout["z_bottom_wrap_axial_m3_base"],
        layout["z_bottom_heater_axial_m3_height"],
        "13",
        "BottomWrapAxial",
        r_insulator_inner,
        r_insulator_outer,
    )

    add_bottom_heater_vial_neck_inner_fillet(
        bottom_comp,
        L,
        dims,
        layout,
        "14",
    )

    cut_radial_gap(
        bottom_comp,
        L,
        r_insulator_inner,
        r_insulator_outer,
        layout["z_bottom_heater_wrap_gap_height"],
        INSULATOR_GAP_WIDTH_MM,
        "15_Bottom_Heater_Gap_Cut_Profile",
        "15_Bottom_Heater_Gap_Cut",
        z_base_mm=layout["z_bottom_heater_wrap_gap_base"],
        gap_half_angle_rad=layout["insulator_gap_half_angle"],
    )

    body = bottom_comp.bRepBodies.item(0)
    body.name = "Bottom_Heater_Body"
    apply_insulator_appearance(body)
    return bottom_comp, _bottom_occ


def create_insulator(design, root, dims, layout):
    """Side insulator wrap annulus: Z = -10% body to 85% of body height."""
    L = length_converter(design)

    z_base = layout["z_sleeve_base"]
    z_height = layout["z_sleeve_total"]
    r_inner = layout["r_insulator_inner"]
    r_outer = layout["r_insulator_outer"]

    insulator_comp, _insulator_occ = new_comp(root, "Side_Insulator")

    base_plane = _offset_plane(
        insulator_comp,
        L,
        z_base,
        "13_Insulator_BasePlane",
    )

    section_sk = insulator_comp.sketches.add(base_plane)
    section_sk.name = "13_Insulator_Section"

    origin = adsk.core.Point3D.create(0, 0, 0)
    circles = section_sk.sketchCurves.sketchCircles
    circles.addByCenterRadius(origin, L(r_outer))
    circles.addByCenterRadius(origin, L(r_inner))

    profile = annulus_profile(section_sk)

    ext_input = insulator_comp.features.extrudeFeatures.createInput(
        profile,
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(L(z_height)))
    extrude_feat = insulator_comp.features.extrudeFeatures.add(ext_input)
    extrude_feat.name = "14_Insulator_Extrude"
    app.log(
        f"14: side insulator wrap annulus Z span "
        f"{z_base:.2f} to {z_base + z_height:.2f} mm."
    )

    add_bottom_wrap_axial_m3_holes(
        insulator_comp,
        L,
        layout["z_side_insulator_axial_m3_base"],
        layout["z_side_insulator_axial_m3_height"],
        "15",
        "BottomWrapAxial",
        r_inner,
        r_outer,
    )

    add_heater_clamp_holes(
        insulator_comp,
        L,
        layout,
        "16",
        r_inner,
        r_outer,
        apply_m3_thread=True,
    )

    add_insulator_bottom_band_m3_holes(
        insulator_comp,
        L,
        layout,
        "17",
        r_inner,
        r_outer,
    )

    add_top_insulator_band_m3_holes(
        insulator_comp,
        L,
        layout,
        "18",
        r_inner,
        r_outer,
    )

    cut_radial_gap(
        insulator_comp,
        L,
        r_inner,
        r_outer,
        layout["z_side_insulator_gap_height"],
        INSULATOR_GAP_WIDTH_MM,
        "19_Insulator_Gap_Cut_Profile",
        "19_Insulator_Gap_Cut",
        z_base_mm=layout["z_side_insulator_gap_base"],
        gap_half_angle_rad=layout["insulator_gap_half_angle"],
    )

    clearance = insulator_gap_clamp_clearance_mm(
        layout, INSULATOR_GAP_WIDTH_MM, r_inner, r_outer
    )
    app.log(
        f"Insulator gap ({INSULATOR_GAP_WIDTH_MM} mm) to nearest seam clamp hole edge: "
        f"{clearance:.2f} mm."
    )
    if clearance < 1.0:
        app.log(
            "Warning: insulator gap is close to seam-side M3 clamp holes; "
            "review clearances in Fusion."
        )

    body = insulator_comp.bRepBodies.item(0)
    body.name = "Side_Insulator_Body"
    apply_insulator_appearance(body)
    return insulator_comp, _insulator_occ


def create_top_insulator(design, root, dims, layout):
    """Top insulator: cap (sleeve ID to insulator OD) plus join ring in the sleeve/heater gap."""
    L = length_converter(design)

    z_cap_base = layout["z_top_insulator_base"]
    z_cap_height = layout["z_top_insulator_height"]
    r_cap_inner = layout["r_sleeve_inner"]
    r_cap_outer = layout["r_insulator_outer"]

    z_ring_base = layout["z_top_insulator_ring_base"]
    z_ring_height = layout["z_top_insulator_ring_height"]
    r_ring_inner = layout["r_top_insulator_ring_inner"]
    r_ring_outer = layout["r_top_insulator_ring_outer"]

    if z_cap_height <= 0:
        raise RuntimeError(
            f"Top insulator cap height must be positive ({z_cap_height:.2f} mm)."
        )
    if z_ring_height <= 0:
        raise RuntimeError(
            f"Top insulator ring height must be positive ({z_ring_height:.2f} mm)."
        )
    if r_cap_outer <= r_cap_inner:
        raise RuntimeError(
            "Top insulator cap outer radius must exceed inner "
            f"(inner {r_cap_inner:.2f} mm, outer {r_cap_outer:.2f} mm)."
        )
    if r_ring_outer <= r_ring_inner:
        raise RuntimeError(
            "Top insulator ring has no radial space after clearances "
            f"(inner {r_ring_inner:.2f} mm, outer {r_ring_outer:.2f} mm)."
        )

    top_comp, _top_occ = new_comp(root, "Top_Insulator")

    cap_plane = _offset_plane(
        top_comp,
        L,
        z_cap_base,
        "18_Top_Insulator_Cap_BasePlane",
    )
    cap_sk = top_comp.sketches.add(cap_plane)
    cap_sk.name = "18_Top_Insulator_Cap_Section"
    origin = adsk.core.Point3D.create(0, 0, 0)
    cap_circles = cap_sk.sketchCurves.sketchCircles
    cap_circles.addByCenterRadius(origin, L(r_cap_outer))
    cap_circles.addByCenterRadius(origin, L(r_cap_inner))
    cap_profile = annulus_profile(cap_sk)

    cap_input = top_comp.features.extrudeFeatures.createInput(
        cap_profile,
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    cap_input.setDistanceExtent(
        False, adsk.core.ValueInput.createByReal(L(z_cap_height))
    )
    cap_feat = top_comp.features.extrudeFeatures.add(cap_input)
    cap_feat.name = "19_Top_Insulator_Cap_Extrude"

    ring_plane = _offset_plane(
        top_comp,
        L,
        z_ring_base,
        "20_Top_Insulator_Ring_BasePlane",
    )
    ring_sk = top_comp.sketches.add(ring_plane)
    ring_sk.name = "20_Top_Insulator_Ring_Section"
    ring_circles = ring_sk.sketchCurves.sketchCircles
    ring_circles.addByCenterRadius(origin, L(r_ring_outer))
    ring_circles.addByCenterRadius(origin, L(r_ring_inner))
    ring_profile = annulus_profile(ring_sk)

    ring_input = top_comp.features.extrudeFeatures.createInput(
        ring_profile,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )
    ring_input.setDistanceExtent(
        False, adsk.core.ValueInput.createByReal(L(z_ring_height))
    )
    ring_feat = top_comp.features.extrudeFeatures.add(ring_input)
    ring_feat.name = "21_Top_Insulator_Ring_Join_Extrude"

    add_top_insulator_band_m3_holes(
        top_comp,
        L,
        layout,
        "22",
        r_ring_inner,
        r_ring_outer,
    )

    app.log(
        "Top insulator cap: Z "
        f"{z_cap_base:.2f} to {layout['z_top_insulator_top']:.2f} mm; "
        f"ID {2.0 * r_cap_inner:.2f} mm (sleeve ID), "
        f"OD {2.0 * r_cap_outer:.2f} mm (insulator OD)."
    )
    app.log(
        "Top insulator ring (join): Z "
        f"{z_ring_base:.2f} to {layout['z_top_insulator_ring_top']:.2f} mm; "
        f"ID {2.0 * r_ring_inner:.2f} mm "
        f"(sleeve OD + {TOP_INSULATOR_RING_GAP_FROM_SLEEVE_OD_DIAMETRAL_MM:.2f} mm gap), "
        f"OD {2.0 * r_ring_outer:.2f} mm "
        f"(insulator ID - {TOP_INSULATOR_RING_GAP_FROM_INSULATOR_ID_RADIAL_MM:.2f} mm)."
    )
    app.log(
        f"Join-band M3: {INSULATOR_BAND_M3_COUNT} holes at Z "
        f"{layout['z_top_insulator_ring_m3_center']:.2f} mm "
        f"({INSULATOR_BAND_M3_ANGULAR_PITCH_DEG:.0f} deg pitch, "
        f"{INSULATOR_BAND_M3_ANGULAR_GAP_DEG:.0f} deg gap at -Y)."
    )

    for i in range(top_comp.bRepBodies.count):
        body = top_comp.bRepBodies.item(i)
        body.name = (
            "Top_Insulator_Body" if i == 0 else f"Top_Insulator_Body_{i + 1}"
        )
        apply_insulator_appearance(body)
    return top_comp, _top_occ


def create_base_insulator(design, root, dims, layout):
    """Circular base insulator below the stack (top at sleeve base, extruded -Z)."""
    L = length_converter(design)

    z_top = layout["z_sleeve_base"]
    body_od = dims["od_glass_body"]
    r_outer = BASE_INSULATOR_OD_MM / 2.0
    r_hole = base_insulator_hole_radius_mm(body_od)

    if r_hole >= r_outer:
        raise RuntimeError(
            "Base insulator centre hole must be smaller than the outer disk "
            f"(hole R {r_hole:.2f} mm, outer R {r_outer:.2f} mm)."
        )

    base_comp, _base_occ = new_comp(root, "Base_Insulator")

    plane_in = base_comp.constructionPlanes.createInput()
    plane_in.setByOffset(
        base_comp.xYConstructionPlane,
        adsk.core.ValueInput.createByReal(L(z_top)),
    )
    top_plane = base_comp.constructionPlanes.add(plane_in)
    top_plane.name = "14_Base_Insulator_TopPlane"

    section_sk = base_comp.sketches.add(top_plane)
    section_sk.name = "14_Base_Insulator_Section"

    origin = adsk.core.Point3D.create(0, 0, 0)
    circles = section_sk.sketchCurves.sketchCircles
    circles.addByCenterRadius(origin, L(r_outer))
    circles.addByCenterRadius(origin, L(r_hole))

    profile = annulus_profile(section_sk)

    ext_input = base_comp.features.extrudeFeatures.createInput(
        profile,
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    bottom_extent = adsk.fusion.DistanceExtentDefinition.create(
        adsk.core.ValueInput.createByReal(L(BASE_INSULATOR_HEIGHT_MM))
    )
    ext_input.setOneSideExtent(
        bottom_extent,
        adsk.fusion.ExtentDirections.NegativeExtentDirection,
    )
    extrude_feat = base_comp.features.extrudeFeatures.add(ext_input)
    extrude_feat.name = "15_Base_Insulator_Extrude"

    add_base_peripheral_holes(
        base_comp, L, layout, top_plane, z_top, "16"
    )

    add_base_peripheral_pockets(
        base_comp, L, layout, top_plane, z_top, "17"
    )

    r_neck_inner, r_neck_outer = base_neck_radii_mm(layout["r_insulator_outer"])

    neck_sk = base_comp.sketches.add(top_plane)
    neck_sk.name = "18_Base_Insulator_Neck_Section"
    neck_circles = neck_sk.sketchCurves.sketchCircles
    neck_circles.addByCenterRadius(origin, L(r_neck_outer))
    neck_circles.addByCenterRadius(origin, L(r_neck_inner))
    neck_profile = annulus_profile(neck_sk)

    neck_ext_in = base_comp.features.extrudeFeatures.createInput(
        neck_profile,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )
    neck_ext_in.setDistanceExtent(
        False, adsk.core.ValueInput.createByReal(L(BASE_INSULATOR_NECK_HEIGHT_MM))
    )
    neck_extrude = base_comp.features.extrudeFeatures.add(neck_ext_in)
    neck_extrude.name = "19_Base_Insulator_Neck_Extrude"

    add_base_neck_bottom_holes(
        base_comp,
        L,
        layout,
        "20",
        r_neck_inner,
        r_neck_outer,
    )

    cut_radial_gap(
        base_comp,
        L,
        r_neck_inner,
        r_neck_outer,
        BASE_INSULATOR_NECK_HEIGHT_MM,
        INSULATOR_GAP_WIDTH_MM,
        "21_Base_Insulator_Neck_Gap_Cut_Profile",
        "21_Base_Insulator_Neck_Gap_Cut",
        z_base_mm=z_top,
        gap_half_angle_rad=layout["insulator_gap_half_angle"],
    )

    add_base_vial_neck(
        base_comp, L, dims, top_plane, "22", layout["z_sleeve_bottom_ext"]
    )

    z_bottom = z_top - BASE_INSULATOR_HEIGHT_MM
    add_base_bottom_insulator_pocket(
        base_comp, L, r_neck_outer, z_bottom, "23"
    )

    add_base_insulator_fillets(
        base_comp,
        L,
        dims,
        z_top,
        r_neck_inner,
        r_neck_outer,
        "24",
    )

    if base_comp.bRepBodies.count < 1:
        raise RuntimeError("Base insulator solid body missing after fillets.")
    body = base_comp.bRepBodies.item(0)
    body.name = "Base_Insulator_Body"
    apply_insulator_appearance(body)
    return base_comp, _base_occ


def apply_glass_appearance(body):
    """Assign a light transparent blue glass appearance when available."""
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return

    preferred = (
        "Glass - Heavy Color (Blue)",
        "Glass (Blue)",
        "Glass - Light Color (Blue)",
        "Glass",
    )

    for lib in app.materialLibraries:
        for name in preferred:
            try:
                appearance = lib.appearances.itemByName(name)
                if appearance:
                    body.appearance = appearance
                    return
            except Exception:
                continue

    try:
        appearances = design.appearances
        appearance = appearances.itemByName("Vial_Glass_LightBlue")
        if not appearance:
            appearance = appearances.add()
            appearance.name = "Vial_Glass_LightBlue"
        appearance.appearanceProperties.itemById(
            "opaque_albedo"
        ).value = adsk.core.Color.create(140, 190, 230, 120)
        appearance.appearanceProperties.itemById(
            "transparent_depth"
        ).value = 0.35
        body.appearance = appearance
    except Exception:
        app.log("Could not assign glass appearance; body left at default material.")


def apply_metal_appearance(body):
    """Assign aluminum or stainless-steel appearance when available."""
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return

    preferred = (
        "Aluminum - Satin",
        "Aluminum - Polished",
        "Aluminum - Anodized Glossy (Grey)",
        "Aluminum - Anodized Glossy (Blue)",
        "Stainless Steel - Satin",
        "Stainless Steel - Polished",
        "Steel - Satin",
    )

    for lib in app.materialLibraries:
        for name in preferred:
            try:
                appearance = lib.appearances.itemByName(name)
                if appearance:
                    body.appearance = appearance
                    return
            except Exception:
                continue

        for i in range(lib.appearances.count):
            try:
                appearance = lib.appearances.item(i)
                name = appearance.name
                if name.startswith("Aluminum") or "Stainless" in name:
                    body.appearance = appearance
                    return
            except Exception:
                continue

    try:
        appearances = design.appearances
        appearance = appearances.itemByName("Metal_Sleeve_Aluminum")
        if not appearance:
            appearance = appearances.add()
            appearance.name = "Metal_Sleeve_Aluminum"
        appearance.appearanceProperties.itemById(
            "opaque_albedo"
        ).value = adsk.core.Color.create(190, 194, 198, 255)
        body.appearance = appearance
    except Exception:
        app.log("Could not assign metal appearance; sleeve left at default material.")


def apply_flex_heater_appearance(body):
    """Assign Kapton / polyimide amber appearance (reference #CC7722)."""
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return

    preferred = (
        "Polyimide",
        "Plastic - Matte (Amber)",
        "Plastic - Translucent (Amber)",
    )

    for lib in app.materialLibraries:
        for name in preferred:
            try:
                appearance = lib.appearances.itemByName(name)
                if appearance:
                    body.appearance = appearance
                    return
            except Exception:
                continue

        for i in range(lib.appearances.count):
            try:
                appearance = lib.appearances.item(i)
                name = appearance.name
                if "Kapton" in name or "Polyimide" in name:
                    body.appearance = appearance
                    return
            except Exception:
                continue

    try:
        appearances = design.appearances
        appearance = appearances.itemByName("Flex_Heater_Kapton")
        if not appearance:
            appearance = appearances.add()
            appearance.name = "Flex_Heater_Kapton"
        r, g, b = KAPTON_COLOR_RGB
        appearance.appearanceProperties.itemById(
            "opaque_albedo"
        ).value = adsk.core.Color.create(r, g, b, 235)
        appearance.appearanceProperties.itemById(
            "transparent_depth"
        ).value = 0.12
        body.appearance = appearance
    except Exception:
        app.log("Could not assign flex heater appearance; left at default material.")


def apply_insulator_appearance(body):
    """Assign beige insulator appearance when available."""
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return

    preferred = (
        "Plastic - Matte (Beige)",
        "Paint - Enamel (Beige)",
        "Plastic - Matte (Tan)",
    )

    for lib in app.materialLibraries:
        for name in preferred:
            try:
                appearance = lib.appearances.itemByName(name)
                if appearance:
                    body.appearance = appearance
                    return
            except Exception:
                continue

        for i in range(lib.appearances.count):
            try:
                appearance = lib.appearances.item(i)
                name = appearance.name
                if "Beige" in name or "Tan" in name:
                    body.appearance = appearance
                    return
            except Exception:
                continue

    try:
        appearances = design.appearances
        appearance = appearances.itemByName("Insulator_Beige")
        if not appearance:
            appearance = appearances.add()
            appearance.name = "Insulator_Beige"
        r, g, b = INSULATOR_COLOR_RGB
        appearance.appearanceProperties.itemById(
            "opaque_albedo"
        ).value = adsk.core.Color.create(r, g, b, 255)
        body.appearance = appearance
    except Exception:
        app.log("Could not assign insulator appearance; left at default material.")
