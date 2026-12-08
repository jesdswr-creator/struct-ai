"""Independent hand/rational references. NO production kernel, units or registry imports.

Numbers are explicit test transcriptions from the source adoption note, not values
read out of the implementation. Fixtures represent declared EXTERNAL actions/strengths;
they do not establish physical flexural capacities or a real project/material certificate.
"""

from fractions import Fraction as F
from math import pi, sqrt


def base(operation):
    return {
        "operation": operation,
        "calculation_label": (
            "SAMPLE - synthetic ductile subchecks; external inputs are test declarations"
        ),
        "source_basis": "IS13920_2016_AMENDMENTS_1_2_DRAFT",
        "acknowledge_unverified": True,
        "concrete_grade": "M25",
        "component_scope": "SUPPLIED_COMPONENT_SUBCHECKS_ONLY",
    }


def steel(grade="Fe415"):
    proof, ultimate = {"Fe415": (430.0, 516.0), "Fe500": (520.0, 624.0), "Fe550": (570.0, 684.0)}[
        grade
    ]
    return {
        "grade": grade,
        "actual_proof_stress_n_mm2": proof,
        "actual_ultimate_stress_n_mm2": ultimate,
        "elongation_percent": 18.0,
        "is1786_conformity_declared": True,
        "material_test_reference": (
            "SAMPLE synthetic tensile-test inputs, NOT an actual product certificate"
        ),
    }


def layers(top, bottom):
    return {
        "top_count": top,
        "top_diameter_mm": 20.0,
        "bottom_count": bottom,
        "bottom_diameter_mm": 20.0,
    }


def beam_confinement_geometry():
    return {
        "core_outer_width_mm": 260.0,
        "core_outer_depth_mm": 460.0,
        "effective_link_dimension_mm": 260.0,
        "effective_dimension_basis": "EXTERNALLY_ESTABLISHED_7_6_1_C_2_H_NOT_DERIVED",
        "crossties_or_overlapping_links_present": True,
        "request_effective_link_h_derivation": False,
        "external_link_layout_reference": (
            "SAMPLE externally declared 260 x 460 mm outer core and h=260 mm with cross-ties; "
            "NOT a generated or independently verified drawing"
        ),
        "all_longitudinal_bars_restrained_and_hooks_anchored_declared": True,
        "uniform_link_bar_diameter_matches_links_declared": True,
    }


def beam_input():
    return base("DUCTILE_BEAM") | {
        "geometry": {
            "web_width_mm": 300.0,
            "overall_depth_mm": 500.0,
            "minimum_effective_depth_mm": 450.0,
            "maximum_effective_depth_mm": 460.0,
            "clear_span_mm": 6000.0,
            "support_width_a_mm": 400.0,
            "support_width_b_mm": 450.0,
            "factored_axial_compression_kn": 0.0,
            "scope": "UNIFORM_RECTANGLE_CENTERED_SUPPORTS_NO_TORSION",
        },
        "longitudinal_steel": steel("Fe500"),
        "transverse_steel": steel(),
        "end_a_bars": layers(6, 3),
        "end_b_bars": layers(5, 3),
        "minimum_bars_along_span": layers(2, 2),
        "maximum_bars_along_span": layers(6, 4),
        "bar_count_envelopes_and_uniform_face_diameters_declared": True,
        "actions": {
            "a_sagging_capacity_kn_m": 240.0,
            "a_hogging_capacity_kn_m": 360.0,
            "b_sagging_capacity_kn_m": 210.0,
            "b_hogging_capacity_kn_m": 300.0,
            "dead_reaction_a_kn": 40.0,
            "live_reaction_a_kn": 10.0,
            "dead_reaction_b_kn": 50.0,
            "live_reaction_b_kn": 15.0,
            "linear_shear_envelope_a_kn": 150.0,
            "linear_shear_envelope_b_kn": 160.0,
            "linear_shear_envelope_anywhere_kn": 180.0,
            "all_gravity_loads_downward_declared": True,
            "gravity_basis": "UNFACTORED_SIMPLY_SUPPORTED_END_REACTIONS",
            "capacity_basis": "NOMINAL_IS456_CAPACITIES_NOT_REDUCED_DOMAIN",
            "capacities_match_supplied_bars_declared": True,
            "external_actions_and_capacity_reference": (
                "SAMPLE independent arithmetic test only; these synthetic external "
                "strengths are NOT physical capacities verified against a drawing or M1"
            ),
        },
        "links": {
            "diameter_mm": 10.0,
            "effective_legs": 2,
            "end_a_spacing_mm": 100.0,
            "end_b_spacing_mm": 100.0,
            "remaining_spacing_mm": 100.0,
            "provided_close_length_a_mm": 1000.0,
            "provided_close_length_b_mm": 1000.0,
            "first_link_a_mm": 50.0,
            "first_link_b_mm": 50.0,
            "hook_angle_degrees": 135.0,
            "hook_tail_mm": 80.0,
            "closed_vertical_links_and_core_anchorage_declared": True,
        },
        "confinement": beam_confinement_geometry(),
        "no_splices_or_construction_joints_declared": True,
        "potential_hinges_only_at_ends_declared": True,
    }


def column_input():
    return base("DUCTILE_COLUMN") | {
        "geometry": {
            "width_x_mm": 400.0,
            "depth_y_mm": 400.0,
            "clear_height_mm": 3000.0,
            "core_outer_width_mm": 300.0,
            "core_outer_depth_mm": 300.0,
            "effective_link_dimension_mm": 300.0,
            "effective_dimension_basis": "EXTERNALLY_ESTABLISHED_7_6_1_C_2_H_NOT_DERIVED",
            "crossties_or_overlapping_links_present": False,
            "request_effective_link_h_derivation": False,
            "maximum_parallel_leg_spacing_mm": 284.0,
            "external_link_layout_reference": (
                "SAMPLE lone closed 300 mm outer hoop; no actual project drawing verified"
            ),
            "all_longitudinal_bars_restrained_and_hooks_anchored_declared": True,
        },
        "transverse_steel": steel(),
        "links": {
            "diameter_mm": 16.0,
            "special_spacing_mm": 50.0,
            "ordinary_spacing_mm": 150.0,
            "special_length_bottom_mm": 600.0,
            "special_length_top_mm": 600.0,
            "hook_angle_degrees": 135.0,
            "hook_tail_mm": 130.0,
            "external_shear_required_single_link_bar_area_mm2": 60.0,
            "shear_checked_at_all_selected_spacings_declared": True,
            "external_shear_design_reference": (
                "SAMPLE synthetic external single-bar area demand; shear calculation "
                "itself is not performed"
            ),
            "no_construction_joints_in_special_zones_declared": True,
        },
        "largest_beam_longitudinal_bar_mm": 20.0,
        "smallest_column_longitudinal_bar_mm": 20.0,
        "largest_column_longitudinal_bar_mm": 25.0,
        "seismic_axial_compression_envelope_kn": 1000.0,
        "external_seismic_action_reference": (
            "SAMPLE synthetic supplied envelope, not building analysis"
        ),
        "inflection_within_middle_half_all_cases_declared": True,
        "significant_stiffness_variation_present": False,
        "supported_or_supporting_discontinued_stiff_member": False,
        "terminates_in_footing": True,
        "provided_footing_extension_mm": 300.0,
        "all_splices_absent_declared": True,
    }


def case(above, below, left, right, shear):
    return {
        "column_above_min_capacity_kn_m": float(above),
        "column_below_min_capacity_kn_m": float(below),
        "beam_left_nominal_capacity_kn_m": float(left),
        "beam_right_nominal_capacity_kn_m": float(right),
        "horizontal_joint_shear_kn": float(shear),
    }


def joint_input():
    return base("DUCTILE_JOINT") | {
        "joint_scope": "CENTERED_BEAMS_NOT_WIDER_THAN_RECTANGULAR_COLUMN",
        "column_width_x_mm": 400.0,
        "column_depth_y_mm": 500.0,
        "largest_beam_bar_x_mm": 20.0,
        "largest_beam_bar_y_mm": 25.0,
        "effective_joint_area_x_mm2": 150000.0,
        "effective_joint_area_y_mm2": 180000.0,
        "confinement_classification": "FOUR_FACES",
        "x_positive": case(520, 500, 300, 280, 700),
        "x_negative": case(480, 460, 320, 290, -800),
        "y_positive": case(450, 470, 250, 260, 750),
        "y_negative": case(440, 430, 240, 275, -850),
        "all_factored_axial_combinations_enveloped_declared": True,
        "beam_nominal_capacities_not_reduced_declared": True,
        "joint_shear_overstrength_basis_declared": True,
        "joint_shear_tensile_stress_factor": 1.25,
        "effective_area_and_confinement_classification_declared": True,
        "beam_column_opposing_moment_senses_declared": True,
        "external_capacity_and_joint_shear_reference": (
            "SAMPLE independent synthetic sum/force inputs only, not generated "
            "nominal capacities or a load-case envelope"
        ),
        "external_effective_area_and_confinement_reference": (
            "SAMPLE declared external areas/class only; no automatic joint-width "
            "derivation or drawing verification"
        ),
        "request_effective_width_derivation": False,
    }


FACTORIES = {
    "DUCTILE_BEAM": beam_input,
    "DUCTILE_COLUMN": column_input,
    "DUCTILE_JOINT": joint_input,
}


def rational(value):
    return F(str(value))


def beam_reference(p):
    """Independent force equilibrium in kN,m and rational coefficients, not N,mm helpers."""
    a, g, links = p["actions"], p["geometry"], p["links"]
    span_m = rational(g["clear_span_mm"]) / 1000
    rg = [
        F(6, 5) * (rational(a[f"dead_reaction_{end}_kn"]) + rational(a[f"live_reaction_{end}_kn"]))
        for end in ("a", "b")
    ]
    rh = (
        F(7, 5)
        * (rational(a["a_sagging_capacity_kn_m"]) + rational(a["b_hogging_capacity_kn_m"]))
        / span_m
    )
    lh = (
        F(7, 5)
        * (rational(a["a_hogging_capacity_kn_m"]) + rational(a["b_sagging_capacity_kn_m"]))
        / span_m
    )
    states = [rg[0] - rh, rg[1] + rh, rg[0] + lh, rg[1] - lh]
    bound = max(*(abs(v) for v in states), rational(a["linear_shear_envelope_anywhere_kn"]))
    fck = {"M25": 25, "M30": 30, "M35": 35, "M40": 40}[p["concrete_grade"]]
    fy = {"Fe415": 415, "Fe500": 500, "Fe550": 550}[p["longitudinal_steel"]["grade"]]
    gross = g["web_width_mm"] * g["overall_depth_mm"]
    result = {
        "right_a": float(states[0]),
        "right_b": float(states[1]),
        "left_a": float(states[2]),
        "left_b": float(states[3]),
        "whole_span_shear_bound": float(bound),
        "minimum_face_area_gross_basis": float(F(6, 25)) * sqrt(fck) * gross / fy,
        "maximum_face_area_gross_basis": gross / 40,
        "required_close_length_each_end": 2 * g["maximum_effective_depth_mm"],
        "maximum_end_link_spacing": min(
            g["minimum_effective_depth_mm"] / 4,
            6
            * min(
                p["minimum_bars_along_span"]["top_diameter_mm"],
                p["minimum_bars_along_span"]["bottom_diameter_mm"],
            ),
            100,
        ),
    }
    area = links["effective_legs"] * pi * (links["diameter_mm"] / 2) ** 2
    for region in ("end_a", "end_b", "remaining"):
        if links[region + "_spacing_mm"] is not None:
            result[region + "_link_only_shear_capacity"] = (
                float(F(87, 100) * 415)
                * area
                * (g["minimum_effective_depth_mm"] / links[region + "_spacing_mm"])
                / 1000
            )
    result.update(beam_confinement_reference(p))
    return result


def beam_confinement_reference(p):
    """Independent exact ratios and end-region expressions; no kernel/data imports."""
    g, c, links = p["geometry"], p["confinement"], p["links"]
    gross = rational(g["web_width_mm"]) * rational(g["overall_depth_mm"])
    core = rational(c["core_outer_width_mm"]) * rational(c["core_outer_depth_mm"])
    h = rational(c["effective_link_dimension_mm"])
    fck = {"M25": 25, "M30": 30, "M35": 35, "M40": 40}[p["concrete_grade"]]
    fy = {"Fe415": 415, "Fe500": 500, "Fe550": 550}[p["transverse_steel"]["grade"]]
    lo = max(g["web_width_mm"], g["overall_depth_mm"], g["clear_span_mm"] / 6, 450)
    result = {
        "beam_confined_core_area": float(core),
        "beam_external_effective_link_h": float(h),
        "beam_provided_single_link_bar_area": pi * (links["diameter_mm"] / 2) ** 2,
        "beam_required_special_end_length": lo,
        "beam_required_combined_end_length": max(lo, 2 * g["maximum_effective_depth_mm"]),
        "beam_special_spacing_limit": 6
        * min(
            p["minimum_bars_along_span"]["top_diameter_mm"],
            p["minimum_bars_along_span"]["bottom_diameter_mm"],
        ),
    }
    for end in ("a", "b"):
        pitch = rational(links[f"end_{end}_spacing_mm"])
        product = pitch * h * fck / fy
        branches = [F(9, 50) * product * (gross - core) / core, product / 20]
        prefix = f"end_{end}_confinement_area_"
        result[prefix + "core_ratio_branch"] = float(branches[0])
        result[prefix + "minimum_branch"] = float(branches[1])
        result[prefix + "required"] = float(max(branches))
    return result


def column_reference(p):
    """Independent reduced rational expression, then one-bar circle area."""
    g, links = p["geometry"], p["links"]
    outer = rational(g["width_x_mm"]) * rational(g["depth_y_mm"])
    inner = rational(g["core_outer_width_mm"]) * rational(g["core_outer_depth_mm"])
    fy = {"Fe415": 415, "Fe500": 500, "Fe550": 550}[p["transverse_steel"]["grade"]]
    fck = {"M25": 25, "M30": 30, "M35": 35, "M40": 40}[p["concrete_grade"]]
    base_value = (
        rational(links["special_spacing_mm"])
        * rational(g["effective_link_dimension_mm"])
        * fck
        / fy
    )
    first = F(9, 50) * base_value * (outer - inner) / inner
    second = base_value / 20
    return {
        "confinement_area_core_ratio_branch": float(first),
        "confinement_area_minimum_branch": float(second),
        "provided_single_link_bar_area": pi * (links["diameter_mm"] / 2) ** 2,
        "required_single_link_bar_area": float(
            max(first, second, rational(links["external_shear_required_single_link_bar_area_mm2"]))
        ),
        "minimum_special_end_length": max(
            g["width_x_mm"], g["depth_y_mm"], g["clear_height_mm"] / 6, 450
        ),
        "special_spacing_limit": 6 * p["smallest_column_longitudinal_bar_mm"],
        "seismic_axial_capacity_limit": float(F(2, 5) * fck * outer / 1000),
    }


def joint_reference(p):
    fck = {"M25": 25, "M30": 30, "M35": 35, "M40": 40}[p["concrete_grade"]]
    strength = {"FOUR_FACES": 1.5, "THREE_FACES": 1.2, "OTHER": 1}[
        p["confinement_classification"]
    ] * sqrt(fck)
    output = {"joint_concrete_shear_strength": strength}
    for direction in ("x_positive", "x_negative", "y_positive", "y_negative"):
        c = p[direction]
        beam_sum = rational(c["beam_left_nominal_capacity_kn_m"]) + rational(
            c["beam_right_nominal_capacity_kn_m"]
        )
        output[direction + "_required_column_sum"] = float(F(7, 5) * beam_sum)
        output[direction + "_joint_shear_capacity"] = (
            strength * p[f"effective_joint_area_{direction[0]}_mm2"] / 1000
        )
    return output
