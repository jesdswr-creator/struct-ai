"""Independent public-transcription checkpoints, NOT current-code verification.

Values are hand transcribed from the cited 2007 IS 456 OCR / NPTEL lesson tables and
IS 13920:2016 plus Amendments 1/2, not read from struct_ai/codes. A match only
corroborates this historical draft transcription. See docs/CODE_RECORD_REVIEW.md.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reference:
    value: float | None
    units: str
    clause_anchor: str
    evidence: str


def public_reference() -> dict[str, Reference]:
    """Return one independently transcribed reference per implemented record."""
    result: dict[str, Reference] = {}

    def put(prefix, evidence, rows):
        for key, value, unit, clause in rows:
            identifier = prefix + key
            if identifier in result:
                raise AssertionError(f"duplicate reference: {identifier}")
            result[identifier] = Reference(value, unit, clause, evidence)

    # 2016 base, Amendment 1 (2017) and Amendment 2 (2020). Section 7.6's
    # floor branch is corroborated by the separately cited ISSE paper; the
    # published archive PDF text extraction omits that mathematical branch.
    put(
        "is13920_2016.ductile.",
        "D16/A1/A2",
        [
            ("applicability.current_amendment_review", None, "1", "TODO_VERIFY"),
            ("beam.axial_stress_ratio_max", 0.08, "1", "6.1"),
            ("beam.bottom_to_top_min", 0.5, "1", "6.2.3"),
            ("beam.capacity_shear_factor", 1.4, "1", "6.3.3"),
            ("beam.close_zone_depth_factor", 2, "1", "6.3.5"),
            ("beam.continuity_top_max_fraction", 0.25, "1", "6.2.4"),
            ("beam.depth_span_ratio_max", 0.25, "1", "6.1.3"),
            ("beam.end_spacing_bar_factor", 6, "1", "6.3.5"),
            ("beam.end_spacing_depth_fraction", 0.25, "1", "6.3.5"),
            ("beam.end_spacing_max", 100, "mm", "6.3.5"),
            ("beam.face_bar_count_min", 2, "count", "6.2.1"),
            ("beam.first_link_max", 50, "mm", "6.3.5.1"),
            ("beam.gravity_factor", 1.2, "1", "6.3.3"),
            ("beam.link_diameter_min", 8, "mm", "6.3.2"),
            ("beam.longitudinal_diameter_min", 12, "mm", "6.2.1"),
            ("beam.longitudinal_ratio_coefficient", 0.24, "sqrt(N/mm²)", "6.2.1"),
            ("beam.longitudinal_ratio_max", 0.025, "1", "6.2.2"),
            ("beam.remaining_spacing_depth_fraction", 0.5, "1", "6.3.5.2"),
            ("beam.width_min", 200, "mm", "6.1.2"),
            ("column.aspect_ratio_min", 0.4, "1", "7.1.2"),
            ("column.axial_stress_ratio_max", 0.4, "1", "7.1"),
            ("column.beam_bar_factor", 20, "1", "7.1.1"),
            ("column.confinement_area_coefficient", 0.18, "1", "7.6.1"),
            ("column.confinement_area_floor_coefficient", 0.05, "1", "7.6.1"),
            ("column.confinement_effective_link_max", 300, "mm", "7.6.1"),
            ("column.confinement_length_divisor", 6, "1", "7.6.1"),
            ("column.confinement_length_min", 450, "mm", "7.6.1"),
            ("column.confinement_spacing_bar_factor", 6, "1", "7.6.1"),
            ("column.derived_effective_link_h", None, "mm", "TODO_VERIFY"),
            ("column.dimension_min", 300, "mm", "7.1.1"),
            ("column.footing_extension_min", 300, "mm", "7.6.2"),
            ("column.link_diameter_large", 10, "mm", "7.4.2"),
            ("column.link_diameter_small", 8, "mm", "7.4.2"),
            ("column.longitudinal_diameter_threshold", 32, "mm", "7.4.2"),
            ("column.ordinary_spacing_dimension_fraction", 0.5, "1", "7.4.2"),
            ("column.parallel_leg_spacing_max", 300, "mm", "7.4.2"),
            ("joint.beam_overstrength_stress_factor", 1.25, "1", "9.1.2"),
            ("joint.derived_effective_width", None, "mm", "TODO_VERIFY"),
            ("joint.scwb_factor", 1.4, "1", "7.2.1"),
            ("joint.shear_strength.four_faces", 1.5, "sqrt(N/mm²)", "9.1.1"),
            ("joint.shear_strength.other", 1, "sqrt(N/mm²)", "9.1.1"),
            ("joint.shear_strength.three_faces", 1.2, "sqrt(N/mm²)", "9.1.1"),
            ("links.hook_angle", 135, "degree", "6.3.1"),
            ("links.tail_diameter_factor", 8, "1", "6.3.1"),
            ("links.tail_min", 75, "mm", "6.3.1"),
            ("steel.elongation_min", 14.5, "%", "5.3.1"),
            ("steel.fe415", 415, "N/mm²", "5.3.1"),
            ("steel.fe500", 500, "N/mm²", "5.3.1"),
            ("steel.fe550", 550, "N/mm²", "5.3.1"),
            ("steel.proof_to_nominal_max", 1.2, "1", "5.3.2"),
            ("steel.ultimate_to_proof_max", 1.25, "1", "5.3.1"),
            ("steel.ultimate_to_proof_min", 1.15, "1", "5.3.1"),
        ],
    )
    put(
        "is456_2000.",
        "I07",
        [
            ("applicability.current_amendment_review", None, "1", "applicability"),
        ],
    )
    put(
        "is456_2000.beam_checks.",
        "I07/N13/N15/N16",
        [
            ("bond.bundle_2_multiplier", 1.1, "1", "26.2.1.2"),
            ("bond.bundle_3_multiplier", 1.2, "1", "26.2.1.2"),
            ("bond.bundle_4_multiplier", 1.33, "1", "26.2.1.2"),
            ("bond.compression_multiplier", 1.25, "1", "26.2.1.1"),
            ("bond.deformed_multiplier", 1.6, "1", "26.2.1.1"),
            ("cover.extreme", 75, "mm", "26.4.2"),
            ("cover.fire_table16a", None, "mm", "26.4.3"),
            ("cover.mild", 20, "mm", "26.4.2"),
            ("cover.moderate", 30, "mm", "26.4.2"),
            ("cover.severe", 45, "mm", "26.4.2"),
            ("cover.very_severe", 50, "mm", "26.4.2"),
            ("deflection.chart_factors", None, "1", "23.2.1"),
            ("deflection.final_span_divisor", 250, "1", "23.2"),
            ("deflection.post_finish_absolute_limit", 20, "mm", "23.2"),
            ("deflection.post_finish_span_divisor", 350, "1", "23.2"),
            ("shear.maximum_credited_fy", 415, "N/mm²", "40.4"),
            ("shear.maximum_spacing", 300, "mm", "26.5.1.5"),
            ("shear.maximum_spacing_depth_factor", 0.75, "1", "26.5.1.5"),
            ("shear.minimum_stress", 0.4, "N/mm²", "26.5.1.6"),
            ("side_face.depth_with_torsion", 450, "mm", "26.5.1.7"),
            ("side_face.depth_without_torsion", 750, "mm", "26.5.1.3"),
            ("side_face.maximum_spacing", 300, "mm", "26.5.1.3"),
            ("side_face.total_web_ratio", 0.001, "1", "26.5.1.3"),
            ("spacing.horizontal_aggregate_addition", 5, "mm", "26.3.2"),
            ("spacing.maximum_table15", None, "mm", "26.3.3"),
            ("spacing.vertical_aggregate_factor", 2 / 3, "1", "26.3.2"),
            ("spacing.vertical_minimum", 15, "mm", "26.3.2"),
            ("steel.design_stress_factor", 0.87, "1", "40.4"),
            ("steel.fe250.yield_strength", 250, "N/mm²", "Fe250"),
            ("torsion.equivalent_moment_divisor", 1.7, "1", "41.4.2"),
            ("torsion.equivalent_shear_factor", 1.6, "1", "41.3.1"),
            ("torsion.spacing_sum_divisor", 4, "1", "26.5.1.7"),
            ("torsion.transverse_shear_divisor", 2.5, "1", "41.4.3"),
        ],
    )
    for grade, bond, shear in zip(
        (20, 25, 30, 35, 40), (1.2, 1.4, 1.5, 1.7, 1.9), (2.8, 3.1, 3.5, 3.7, 4.0), strict=True
    ):
        put(
            "is456_2000.beam_checks.",
            "I07/N13/N15",
            [
                (f"concrete.m{grade}.strength", grade, "N/mm²", "Table 19"),
                (f"bond.plain_tension.m{grade}", bond, "N/mm²", "26.2.1.1"),
                (f"shear.table20.m{grade}", shear, "N/mm²", "Table 20"),
            ],
        )
    # N13 Table 6.1; each of the 13 axis values and 65 cells is separately checked.
    table19 = (
        (0.15, (0.28, 0.29, 0.29, 0.29, 0.30)),
        (0.25, (0.36, 0.36, 0.37, 0.37, 0.38)),
        (0.50, (0.48, 0.49, 0.50, 0.50, 0.51)),
        (0.75, (0.56, 0.57, 0.59, 0.59, 0.60)),
        (1.0, (0.62, 0.64, 0.66, 0.67, 0.68)),
        (1.25, (0.67, 0.70, 0.71, 0.73, 0.74)),
        (1.50, (0.72, 0.74, 0.76, 0.78, 0.79)),
        (1.75, (0.75, 0.78, 0.80, 0.82, 0.84)),
        (2.0, (0.79, 0.82, 0.84, 0.86, 0.88)),
        (2.25, (0.81, 0.85, 0.88, 0.90, 0.92)),
        (2.50, (0.82, 0.88, 0.91, 0.93, 0.95)),
        (2.75, (0.82, 0.90, 0.94, 0.96, 0.98)),
        (3.0, (0.82, 0.92, 0.96, 0.99, 1.01)),
    )
    for row, (percent, values) in enumerate(table19):
        prefix = f"is456_2000.beam_checks.shear.table19.p{row:02}."
        put(prefix, "N13 Table 6.1", [("percent", percent, "%", "Table 19")])
        for grade, value in zip((20, 25, 30, 35, 40), values, strict=True):
            put(prefix, "N13 Table 6.1", [(f"m{grade}", value, "N/mm²", "Table 19")])

    put(
        "is456_2000.columns.",
        "I07/N21/N26",
        [
            ("biaxial.alpha_lower", 1, "1", "39.6"),
            ("biaxial.alpha_upper", 2, "1", "39.6"),
            ("biaxial.load_ratio_lower", 0.2, "1", "39.6"),
            ("biaxial.load_ratio_upper", 0.8, "1", "39.6"),
            ("biaxial.puz_concrete_factor", 0.45, "1", "39.6"),
            ("biaxial.puz_steel_factor", 0.75, "1", "39.6"),
            ("concrete.axial_ultimate_strain", 0.002, "1", "39.1"),
            ("concrete.bending_ultimate_strain", 0.0035, "1", "38.1"),
            ("concrete.in_situ_factor", 0.67, "1", "38.1"),
            ("concrete.least_strain_multiplier", 0.75, "1", "39.1"),
            ("concrete.partial_factor", 1.5, "1", "38.1"),
            ("concrete.plateau_strain", 0.002, "1", "38.1"),
            ("eccentricity.lateral_dimension_divisor", 30, "1", "25.4"),
            ("eccentricity.minimum_mm", 20, "mm", "25.4"),
            ("eccentricity.unsupported_length_divisor", 500, "1", "25.4"),
            ("longitudinal.maximum_fraction", 0.06, "1", "26.5.3.1"),
            ("longitudinal.maximum_periphery_spacing_mm", 300, "mm", "26.5.3.1"),
            ("longitudinal.minimum_bar_count", 4, "1", "26.5.3.1"),
            ("longitudinal.minimum_bar_diameter_mm", 12, "mm", "26.5.3.1"),
            ("longitudinal.minimum_fraction", 0.008, "1", "26.5.3.1"),
            ("member.short_slenderness_limit", 12, "1", "25.1.2"),
            ("member.unsupported_length_factor", 60, "1", "25.3.1"),
        ],
    )
    put(
        "is456_2000.flexure.",
        "I07/N02/N04/N08/N10",
        [
            ("annex_g.centroid_factor", 0.42, "1", "Annex G"),
            ("annex_g.resultant_factor", 0.36, "1", "Annex G"),
            ("concrete.peak_stress_factor", 0.446, "1", "38.1"),
            ("concrete.plateau_strain", 0.002, "1", "38.1"),
            ("concrete.ultimate_strain", 0.0035, "1", "38.1"),
            ("flange.isolated_denominator_offset", 4, "1", "23.1.2"),
            ("flange.isolated_l_numerator_factor", 0.5, "1", "23.1.2"),
            ("flange.l_span_divisor", 12, "1", "23.1.2"),
            ("flange.l_thickness_factor", 3, "1", "23.1.2"),
            ("flange.t_span_divisor", 6, "1", "23.1.2"),
            ("flange.t_thickness_factor", 6, "1", "23.1.2"),
            ("flange.transverse_reinforcement_ratio", 0.6, "1", "23.1.1"),
            ("reinforcement.maximum_compression_ratio", 0.04, "1", "26.5.1.2"),
            ("reinforcement.maximum_tension_ratio", 0.04, "1", "26.5.1.1"),
            ("reinforcement.minimum_tension_factor", 0.85, "N/mm²", "26.5.1.1"),
            ("steel.elastic_modulus", 200000, "N/mm²", "38.1"),
            ("steel.fe415.yield_strength", 415, "N/mm²", "38.1"),
            ("steel.fe500.yield_strength", 500, "N/mm²", "38.1"),
            ("steel.minimum_plastic_tension_strain", 0.002, "1", "38.1"),
            ("steel.partial_factor", 1.15, "1", "38.1"),
        ],
    )
    for n, (stress, strain) in enumerate(
        ((0.8, 0), (0.85, 0.0001), (0.9, 0.0003), (0.95, 0.0007), (0.975, 0.001), (1, 0.002)), 1
    ):
        put(
            "is456_2000.flexure.steel.curve.",
            "N02 §1.2.4",
            [
                (f"p{n}.stress_ratio", stress, "1", "38.1"),
                (f"p{n}.plastic_strain", strain, "1", "38.1"),
            ],
        )
    put(
        "is456_2000.footing.",
        "I07/N28",
        [
            ("bar_depth_fraction_max", 0.125, "1", "26.5.2.2"),
            ("cover_min", 50, "mm", "26.4.2.2"),
            ("edge_thickness_min", 150, "mm", "34.1.2"),
            ("main_spacing_depth_factor", 3, "1", "26.3.3"),
            ("main_spacing_max", 300, "mm", "26.3.3"),
            ("one_way_critical_depth_factor", 1, "1", "34.2.4.1"),
            ("punching_critical_depth_factor", 0.5, "1", "34.2.4.1"),
            ("punching_shape_max", 1, "1", "31.6.3.1"),
            ("punching_shape_offset", 0.5, "1", "31.6.3.1"),
            ("punching_strength_coefficient", 0.25, "sqrt(N/mm²)", "31.6.3.1"),
            ("rc_unit_weight", 25, "kN/m³", "19.2.1"),
            ("slab_k_unenhanced", 1, "1", "40.2.1.1"),
            ("slab_k_unenhanced_min_depth", 300, "mm", "40.2.1.1"),
            ("slab_max_shear_fraction", 0.5, "1", "40.2.3.1"),
            ("slab_minimum_steel_ratio", 0.0012, "1", "26.5.2.1"),
            ("thick_section_threshold", 1000, "mm", "34.5.2"),
        ],
    )
    put(
        "is456_2000.footing_transfer.",
        "I07/N29",
        [
            ("bearing_stress_factor", 0.45, "1", "34.4"),
            ("compression_steel_factor", 0.67, "1", "34.4.1"),
            ("interface_bar_count_min", 4, "1", "34.4.3"),
            ("interface_steel_min_ratio", 0.005, "1", "34.4.3"),
        ],
    )
    put(
        "is456_2000.transverse.",
        "I07/N21",
        [
            ("tie_diameter_longitudinal_factor", 0.25, "1", "26.5.3.2"),
            ("tie_diameter_minimum", 6, "mm", "26.5.3.2"),
            ("tie_pitch_longitudinal_factor", 16, "1", "26.5.3.2"),
            ("tie_pitch_maximum", 300, "mm", "26.5.3.2"),
        ],
    )
    return result
