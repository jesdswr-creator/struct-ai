"""Deterministic rectangular column interaction and IS456 draft load-contour checks.

Section integration uses N, mm and N/mm². Public actions/curves use kN and kN m.
No frame analysis, inferred lengths, automatic section resizing or SP16 charts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import pairwise

from struct_ai import __version__
from struct_ai.checks import CheckResult
from struct_ai.codes.registry import CodeRegistry
from struct_ai.design.beam_check_models import TraceQuantity
from struct_ai.design.beam_materials import FlexureData, SteelLaw
from struct_ai.design.column_domain import ConvexDomain, conservative_domain, minimum_turn
from struct_ai.design.column_materials import ColumnConcrete, ColumnData
from struct_ai.design.column_models import (
    Axis,
    ColumnAssessmentInput,
    ColumnAssessmentResult,
    ColumnAssessmentRun,
    ColumnBar,
    ColumnBarState,
    ColumnCapacity,
    ColumnCurve,
    ColumnLoadCase,
    ColumnParameters,
    ColumnSectionState,
    InteractionCoordinate,
)
from struct_ai.exceptions import CodeDataError, ScopeRefusal, SolverFailure
from struct_ai.serialization import content_hash
from struct_ai.units import kn_to_n, mm_to_m, n_mm_to_kn_m, n_to_kn

# Computational tolerances / display resolution, NOT IS-code coefficients or pass tolerances.
CURVE_INTERVALS = 160
VERIFICATION_INTERVALS = 640
CURVE_TURN_ROUNDOFF = 1e-12  # signed-sine roundoff only, never a capacity allowance
MAX_ROOT_ITERATIONS = 100


def cage_bars(request: ColumnAssessmentInput) -> tuple[ColumnBar, ...]:
    """Generate each corner ONCE with symmetric pairs, never round a bar area. Units: mm, mm²."""
    g, c = request.geometry, request.cage
    x = g.width_x_mm / 2 - c.centroid_from_x_face_mm
    y = g.depth_y_mm / 2 - c.centroid_from_y_face_mm
    area = math.pi * c.bar_diameter_mm**2 / 4
    # Algebraic symmetry about zero avoids asymmetry from cumulatively adding pitch.
    xs = tuple(
        x * (2 * i - c.bars_per_width_face + 1) / (c.bars_per_width_face - 1)
        for i in range(c.bars_per_width_face)
    )
    ys = tuple(
        y * (2 * i - c.bars_per_depth_face + 1) / (c.bars_per_depth_face - 1)
        for i in range(1, c.bars_per_depth_face - 1)
    )
    points = [(xx, yy) for yy in (-y, y) for xx in xs]
    points.extend((xx, yy) for xx in (-x, x) for yy in ys)
    return tuple(ColumnBar(x_mm=xx, y_mm=yy, area_mm2=area) for xx, yy in sorted(points))


@dataclass(frozen=True)
class SectionKernel:
    """One symmetric, unconfined section and its actual material laws. Units: section units."""

    request: ColumnAssessmentInput
    bars: tuple[ColumnBar, ...]
    concrete: ColumnConcrete
    steel: SteelLaw

    @property
    def steel_area(self) -> float:
        """Total declared discrete-bar area. Units: mm²."""
        return math.fsum(bar.area_mm2 for bar in self.bars)

    @property
    def compression_endpoint_n(self) -> float:
        """Uniform 0.002 strain endpoint, NOT the 39.3 reduced member formula. Units: N."""
        g = self.request.geometry
        return self.concrete.stress(self.concrete.axial_ultimate) * (
            g.width_x_mm * g.depth_y_mm - self.steel_area
        ) + self.steel_area * self.steel.stress(self.concrete.axial_ultimate)

    def state(self, axis: Axis, q: float) -> ColumnSectionState:
        """Evaluate exact concrete + centroid steel minus displaced concrete at D/x=q. Units: SI."""
        g = self.request.geometry
        width, depth = (g.width_x_mm, g.depth_y_mm) if axis == "X" else (g.depth_y_mm, g.width_x_mm)
        high, low = self.concrete.edge_strains(q)
        stress_integral, first_integral = self.concrete.integrals(depth, high, low)
        concrete_force = width * stress_integral
        first_moment = width * first_integral
        bars = []
        moments = []
        for bar in self.bars:
            coordinate = bar.y_mm if axis == "X" else bar.x_mm
            z = depth / 2 - coordinate
            strain = high + (low - high) * (z / depth)
            steel_stress = self.steel.stress(strain)
            displaced = self.concrete.stress(strain)
            force = bar.area_mm2 * (steel_stress - displaced)
            bars.append(
                ColumnBarState(
                    depth_from_compression_face_mm=z,
                    strain=strain,
                    steel_stress_n_mm2=steel_stress,
                    displaced_concrete_stress_n_mm2=displaced,
                    net_force_n=force,
                )
            )
            moments.append(force * coordinate)
        steel_force = math.fsum(bar.net_force_n for bar in bars)
        axial = concrete_force + steel_force
        # The uniform endpoint is analytically concentric for the declared symmetric cage.
        moment = 0.0 if q == 0 else math.fsum((concrete_force * depth / 2, -first_moment, *moments))
        if moment < 0 or not math.isfinite(axial + moment):
            raise SolverFailure(
                "Column section equilibrium is not finite and sign-consistent.",
                clause="M3 NUMERICAL SECTION EQUILIBRIUM",
                value={"P_N": axial, "M_Nmm": moment, "q": q, "axis": axis},
                limit=(
                    "finite compression-positive axial force and nonnegative positive-branch moment"
                ),
            )
        return ColumnSectionState(
            axis=axis,
            regime="UNIFORM_COMPRESSION"
            if q == 0
            else "FULL_COMPRESSION"
            if q <= 1
            else "PARTIAL_COMPRESSION",
            depth_over_neutral_axis=q,
            neutral_axis_mm=None if q == 0 else depth / q,
            compression_edge_strain=high,
            opposite_edge_strain=low,
            concrete_force_n=concrete_force,
            concrete_first_moment_n_mm=first_moment,
            steel_net_force_n=steel_force,
            axial_force_kn=n_to_kn(axial),
            moment_kn_m=n_mm_to_kn_m(moment),
            bars=tuple(bars),
        )

    def capacity(self, axis: Axis, target_kn: float) -> ColumnCapacity:
        """Invert axial equilibrium, never interpolate display curves. Units: SI.

        Report the smaller endpoint moment after tightly converging BOTH bracket states.
        The root tolerance cannot turn a failing structural demand/capacity check into a pass.
        """
        endpoint = n_to_kn(self.compression_endpoint_n)
        if not 0 <= target_kn < endpoint:
            raise ScopeRefusal(
                "REVISE SECTION: compression reaches/exceeds the concentric strain endpoint. "
                "No positive moment capacity is available for minimum-eccentricity assessment.",
                clause="IS 456:2000 39.1 / 39.2 / 39.6 — draft section capacity domain",
                value={"compression_kn": target_kn},
                limit={"strictly_less_than_kn": endpoint, "tension_member_design": False},
            )
        lower = self.state(axis, 0.0)
        upper = self.state(axis, 1.0)
        while upper.axial_force_kn > target_kn:
            upper = self.state(axis, upper.depth_over_neutral_axis * 2)
            if upper.depth_over_neutral_axis > 1e6:
                raise SolverFailure(
                    "Unable to bracket column axial equilibrium.",
                    clause="M3 ROOT BRACKET",
                    value=upper.axial_force_kn,
                    limit={"target_kn": target_kn, "q_max": 1e6},
                )
        tolerance_n = max(1e-6, self.compression_endpoint_n * 1e-11)
        for iteration in range(1, MAX_ROOT_ITERATIONS + 1):
            mid = self.state(
                axis, (lower.depth_over_neutral_axis + upper.depth_over_neutral_axis) / 2
            )
            if (
                not upper.axial_force_kn - n_to_kn(tolerance_n)
                <= mid.axial_force_kn
                <= lower.axial_force_kn + n_to_kn(tolerance_n)
            ):
                raise SolverFailure(
                    "Nonmonotone axial response invalidates the column root bracket.",
                    clause="M3 AXIAL ORDER CHECK",
                    value=mid.axial_force_kn,
                    limit=(upper.axial_force_kn, lower.axial_force_kn),
                )
            if mid.axial_force_kn >= target_kn:
                lower = mid
            else:
                upper = mid
            residuals = [kn_to_n(point.axial_force_kn - target_kn) for point in (lower, upper)]
            if max(abs(r) for r in residuals) <= tolerance_n:
                chosen = min((lower, upper), key=lambda state: state.moment_kn_m)
                return ColumnCapacity(
                    state=chosen,
                    target_axial_force_kn=target_kn,
                    axial_residual_n=kn_to_n(chosen.axial_force_kn - target_kn),
                    axial_numerical_tolerance_n=tolerance_n,
                    moment_bracket_width_kn_m=abs(lower.moment_kn_m - upper.moment_kn_m),
                    root_iterations=iteration,
                    conservative_domain_bound_kn_m=None,
                    used_moment_capacity_kn_m=chosen.moment_kn_m,
                    conservative_reduction_kn_m=0.0,
                )
        raise SolverFailure(
            "Column axial-equilibrium inversion did not converge; no capacity was published.",
            clause="M3 NUMERICAL ROOT CONVERGENCE",
            value={"iterations": MAX_ROOT_ITERATIONS, "target_kn": target_kn},
            limit={"axial_error_n": tolerance_n},
        )

    def verification_ratios(self, axis: Axis) -> tuple[float, ...]:
        """Dense sampling plus both sides of each material-strain transition. Units: D/x."""
        depth = (
            self.request.geometry.depth_y_mm if axis == "X" else self.request.geometry.width_x_mm
        )
        ratios = {i / (VERIFICATION_INTERVALS - i) for i in range(VERIFICATION_INTERVALS)}
        ratios.update((1 - 1e-4, 1.0, 1 + 1e-4))
        steel_strains = [
            r * self.steel.design_yield / self.steel.elastic_modulus + plastic
            for r, plastic in self.steel.data.cold_worked_points
        ]
        strains = (0.0, self.concrete.plateau, *steel_strains, *(-e for e in steel_strains))
        ultimate, factor = self.concrete.ultimate, self.concrete.least_multiplier
        for bar in self.bars:
            z = depth / 2 - (bar.y_mm if axis == "X" else bar.x_mm)
            for strain in strains:
                candidates = []
                denominator = ultimate * z / depth - strain * factor
                if denominator != 0:
                    q = (ultimate - strain * (1 + factor)) / denominator
                    if 1e-8 < q < 1:
                        candidates.append(q)
                q = depth / z * (1 - strain / ultimate)
                if q >= 1:
                    candidates.append(q)
                for q in candidates:
                    ratios.update((q * (1 - 1e-4), q, q * (1 + 1e-4)))
        # Merge floating duplicates, not distinct material regimes. Tiny intervals at
        # a repeated corner/layer otherwise make angular tests pure roundoff.
        ordered = []
        for q in sorted(ratios):
            if not ordered or q - ordered[-1] > 1e-8 * max(1.0, q):
                ordered.append(q)
        return tuple(ordered)

    def _positive_branch(
        self, axis: Axis, ratios: tuple[float, ...]
    ) -> tuple[InteractionCoordinate, ...]:
        states = [self.state(axis, q) for q in ratios]
        if any(b.axial_force_kn >= a.axial_force_kn for a, b in pairwise(states)):
            raise SolverFailure(
                "Interaction sampling failed strict axial-order verification.",
                clause="M3 INTERACTION AXIAL ORDER",
                value=axis,
                limit="decreasing force as D/x increases",
            )
        tension = n_to_kn(self.steel_area * self.steel.design_yield)
        return (
            InteractionCoordinate(axial_force_kn=-tension, moment_kn_m=0.0),
            *(
                InteractionCoordinate(axial_force_kn=s.axial_force_kn, moment_kn_m=s.moment_kn_m)
                for s in reversed(states)
            ),
        )

    def curve_and_domain(self, axis: Axis) -> tuple[ColumnCurve, ConvexDomain]:
        """Separate plot resolution from dense verification and conservative-domain construction."""
        pure_bending = self.capacity(axis, 0.0)
        plot_ratios = tuple(
            sorted(
                {
                    *(i / (CURVE_INTERVALS - i) for i in range(CURVE_INTERVALS)),
                    pure_bending.state.depth_over_neutral_axis,
                }
            )
        )
        positive = self._positive_branch(axis, plot_ratios)
        dense = self._positive_branch(axis, self.verification_ratios(axis))

        def signed(branch: tuple[InteractionCoordinate, ...]) -> tuple[InteractionCoordinate, ...]:
            return (
                *branch,
                *(
                    InteractionCoordinate(
                        axial_force_kn=p.axial_force_kn, moment_kn_m=-p.moment_kn_m
                    )
                    for p in reversed(branch[:-1])
                ),
            )

        points = signed(positive)
        dense_turn = minimum_turn(signed(dense))
        domain = conservative_domain(dense)
        displayed_domain = domain.display_coordinates(CURVE_INTERVALS)
        domain_turn = minimum_turn(signed(domain.positive_vertices))
        curve = ColumnCurve(
            axis=axis,
            coordinates=points,
            conservative_coordinates=displayed_domain,
            verification_point_count=len(dense),
            conservative_vertex_count=2 * len(domain.positive_vertices) - 1,
            conservative_domain_convex=domain_turn >= -CURVE_TURN_ROUNDOFF,
            conservative_domain_minimum_turn=domain_turn,
            conservative_axial_lower_kn=domain.axial_lower_kn,
            conservative_axial_upper_kn=domain.axial_upper_kn,
            pure_compression_kn=n_to_kn(self.compression_endpoint_n),
            pure_tension_kn=n_to_kn(self.steel_area * self.steel.design_yield),
            pure_bending_capacity=pure_bending,
            axial_ordered=True,
            signed_curve_closed=True,
            convexity_checked=True,
            sampled_convex=dense_turn >= -CURVE_TURN_ROUNDOFF,
            minimum_normalised_turn=dense_turn,
            convexity_roundoff_tolerance=CURVE_TURN_ROUNDOFF,
        )
        return curve, domain

    def curve(self, axis: Axis) -> ColumnCurve:
        """Return both unchanged raw and conservative signed curves. Units: kN, kN m."""
        return self.curve_and_domain(axis)[0]


def _restrict_capacity(capacity: ColumnCapacity, domain: ConvexDomain) -> ColumnCapacity:
    """An explicitly requested restriction can only REDUCE the exact-root capacity. Units: SI."""
    bound = domain.bound(capacity.target_axial_force_kn)
    if (
        not domain.axial_lower_kn < capacity.target_axial_force_kn < domain.axial_upper_kn
        or bound <= 0
    ):
        raise ScopeRefusal(
            "REVISE SECTION: axial load is outside the explicitly selected conservative domain.",
            clause="M3 CONSERVATIVE CONVEX DOMAIN (additional software restriction)",
            value=capacity.target_axial_force_kn,
            limit={"strict_upper_compression_kn": domain.axial_upper_kn},
        )
    used = min(capacity.state.moment_kn_m, bound)
    return ColumnCapacity.model_validate(
        capacity.model_dump()
        | {
            "conservative_domain_bound_kn_m": bound,
            "used_moment_capacity_kn_m": used,
            "conservative_reduction_kn_m": capacity.state.moment_kn_m - used,
        }
    )


def _check(name: str, demand: float, capacity: float, units: str, clause: str) -> CheckResult:
    """Strict comparisons of returned requirements/provisions. Units: `units`."""
    return CheckResult(
        name=name,
        ok=demand <= capacity,
        clause=clause,
        demand=demand,
        capacity=capacity,
        ratio=demand / capacity,
        units=units,
    )


def biaxial_alpha(data: ColumnData, ratio: float) -> float:
    """Use exact endpoint interpolation, NOT the rounded secondary 0.67+1.67r. Units: 1."""
    low, high = data.number("biaxial.load_ratio_lower"), data.number("biaxial.load_ratio_upper")
    a, b = data.number("biaxial.alpha_lower"), data.number("biaxial.alpha_upper")
    if not 0 < low < high < 1 or not 0 < a < b:
        raise CodeDataError(
            "Invalid biaxial interpolation endpoints.",
            clause="IS 456:2000 39.6 data domain",
            value=(low, high, a, b),
            limit="ordered load ratios and positive exponents",
        )
    if ratio <= low:
        return a
    if ratio >= high:
        return b
    return a + (b - a) * (ratio - low) / (high - low)


def calculate_column_assessment(
    request: ColumnAssessmentInput, registry: CodeRegistry
) -> ColumnAssessmentRun:
    """Fixed validate-data → lengths → cage → same-P capacities → cases → checks. Units: source."""
    tracker = registry.new_tracker()
    if request.source_basis == "CURRENT_AMENDED_CODE":
        registry.require("is456_2000.applicability.current_amendment_review", tracker)
    data = ColumnData(registry, tracker)
    concrete = ColumnConcrete.load(data, request.materials.fck_n_mm2)
    steel = SteelLaw.load(FlexureData(registry, tracker), request.materials.steel_grade)
    g, c, lengths = request.geometry, request.cage, request.lengths
    sx = lengths.effective_length_for_x_bending_mm / g.depth_y_mm
    sy = lengths.effective_length_for_y_bending_mm / g.width_x_mm
    slender_limit = data.number("member.short_slenderness_limit")
    if sx >= slender_limit or sy >= slender_limit:
        raise ScopeRefusal(
            (
                "Slender-column second-order design is not implemented; no section "
                "assessment returned."
            ),
            clause="IS 456:2000 25.1.2 / 39.7",
            value={"lex_over_D": sx, "ley_over_b": sy},
            limit={"both_strictly_less_than": slender_limit},
        )
    bars = cage_bars(request)
    kernel = SectionKernel(request, bars, concrete, steel)
    ast, gross = kernel.steel_area, g.width_x_mm * g.depth_y_mm
    if gross <= ast:
        raise ScopeRefusal(
            "No positive net concrete area.",
            clause="M3 SECTION GEOMETRY",
            value=ast,
            limit={"steel_area_less_than_mm2": gross},
        )
    p = request.factored_compression_kn
    x_capacity, y_capacity = kernel.capacity("X", p), kernel.capacity("Y", p)
    x_curve, x_domain = kernel.curve_and_domain("X")
    y_curve, y_domain = kernel.curve_and_domain("Y")
    curves = (x_curve, y_curve)
    restricted = request.method == "CONSERVATIVE_CONVEX_DOMAIN_WITH_IS456_LOAD_CONTOUR"
    if restricted:
        x_capacity = _restrict_capacity(x_capacity, x_domain)
        y_capacity = _restrict_capacity(y_capacity, y_domain)
    puz = n_to_kn(
        data.number("biaxial.puz_concrete_factor") * request.materials.fck_n_mm2 * (gross - ast)
        + data.number("biaxial.puz_steel_factor") * steel.fy * ast
    )
    alpha = biaxial_alpha(data, p / puz)
    length_divisor = data.number("eccentricity.unsupported_length_divisor")
    dimension_divisor = data.number("eccentricity.lateral_dimension_divisor")
    minimum_eccentricity = data.number("eccentricity.minimum_mm", "mm")
    ex = max(
        lengths.unsupported_length_mm / length_divisor + g.depth_y_mm / dimension_divisor,
        minimum_eccentricity,
    )
    ey = max(
        lengths.unsupported_length_mm / length_divisor + g.width_x_mm / dimension_divisor,
        minimum_eccentricity,
    )
    mx, my = abs(request.factored_moment_x_kn_m), abs(request.factored_moment_y_kn_m)
    load_cases = []
    for name, moment_x, moment_y in (
        ("Actual biaxial actions", mx, my),
        ("Minimum eccentricity about X, actual Y", max(mx, p * mm_to_m(ex)), my),
        ("Minimum eccentricity about Y, actual X", mx, max(my, p * mm_to_m(ey))),
    ):
        x_term = (moment_x / x_capacity.used_moment_capacity_kn_m) ** alpha
        y_term = (moment_y / y_capacity.used_moment_capacity_kn_m) ** alpha
        load_cases.append(
            ColumnLoadCase(
                name=name,
                moment_x_kn_m=moment_x,
                moment_y_kn_m=moment_y,
                x_term=x_term,
                y_term=y_term,
                utilisation=x_term + y_term,
            )
        )
    checks = [
        _check(
            case.name,
            case.utilisation,
            1.0,
            "1",
            "IS 456:2000 25.4 / 39.2 / 39.6 — draft load contour",
        )
        for case in load_cases
    ]
    spacing_x = (g.width_x_mm - 2 * c.centroid_from_x_face_mm) / (c.bars_per_width_face - 1)
    spacing_y = (g.depth_y_mm - 2 * c.centroid_from_y_face_mm) / (c.bars_per_depth_face - 1)
    checks.extend(
        (
            _check(
                "Minimum longitudinal steel",
                data.number("longitudinal.minimum_fraction") * gross,
                ast,
                "mm²",
                "IS 456:2000 26.5.3.1(a); gross section, no oversized-column reduction",
            ),
            _check(
                "Maximum longitudinal steel outside laps",
                ast,
                data.number("longitudinal.maximum_fraction") * gross,
                "mm²",
                "IS 456:2000 26.5.3.1(a); NOT lap-zone or ductile detailing",
            ),
            _check(
                "Minimum longitudinal bar diameter",
                data.number("longitudinal.minimum_bar_diameter_mm", "mm"),
                c.bar_diameter_mm,
                "mm",
                "IS 456:2000 26.5.3.1(d)",
            ),
            _check(
                "Minimum rectangular column bar count",
                data.number("longitudinal.minimum_bar_count"),
                float(len(bars)),
                "1",
                "IS 456:2000 26.5.3.1(c)",
            ),
            _check(
                "Maximum perimeter centre spacing",
                max(spacing_x, spacing_y),
                data.number("longitudinal.maximum_periphery_spacing_mm", "mm"),
                "mm",
                "IS 456:2000 26.5.3.1(g)",
            ),
            _check(
                "Unsupported length between restraints",
                lengths.unsupported_length_mm,
                data.number("member.unsupported_length_factor") * min(g.width_x_mm, g.depth_y_mm),
                "mm",
                "IS 456:2000 25.3.1; both ends laterally restrained",
            ),
            _check(
                "Short-column X slenderness (strict domain checked)",
                sx,
                slender_limit,
                "1",
                "IS 456:2000 25.1.2; equality refused before calculation",
            ),
            _check(
                "Short-column Y slenderness (strict domain checked)",
                sy,
                slender_limit,
                "1",
                "IS 456:2000 25.1.2; equality refused before calculation",
            ),
        )
    )
    for curve, capacity in zip(curves, (x_capacity, y_capacity), strict=True):
        turn = (
            curve.conservative_domain_minimum_turn if restricted else curve.minimum_normalised_turn
        )
        checks.append(
            _check(
                f"{curve.axis} {'conservative domain' if restricted else 'curve'} convexity "
                "— numerical verification gate",
                max(0.0, -turn),
                curve.convexity_roundoff_tolerance,
                "1",
                "M3 numerical verification, NOT an IS-code capacity limit; failure blocks a pass",
            )
        )
        if restricted:
            checks.append(
                _check(
                    f"{curve.axis} conservative capacity never exceeds raw axial root",
                    capacity.used_moment_capacity_kn_m,
                    capacity.state.moment_kn_m,
                    "kN·m",
                    "M3 explicit conservative-domain policy; never an increased capacity",
                )
            )
    parameters = ColumnParameters(
        concrete_peak_factor=concrete.peak_factor,
        concrete_peak_stress_n_mm2=concrete.peak_stress,
        axial_ultimate_strain=concrete.axial_ultimate,
        bending_ultimate_strain=concrete.ultimate,
        plateau_strain=concrete.plateau,
        least_compressed_strain_multiplier=concrete.least_multiplier,
        steel_design_yield_n_mm2=steel.design_yield,
        puz_kn=puz,
        pu_over_puz=p / puz,
        biaxial_alpha=alpha,
        minimum_eccentricity_x_mm=ex,
        minimum_eccentricity_y_mm=ey,
        gross_area_mm2=gross,
        longitudinal_area_mm2=ast,
        net_concrete_area_mm2=gross - ast,
        steel_fraction=ast / gross,
    )
    quantities = tuple(
        TraceQuantity(name=name, value=value, units=units, basis=basis)
        for name, value, units, basis in (
            (
                "Supplied compression",
                p,
                "kN",
                "Explicit already-factored input, compression positive",
            ),
            (
                "X used moment capacity at supplied Pu",
                x_capacity.used_moment_capacity_kn_m,
                "kN·m",
                "Raw axial root plus any explicitly selected conservative restriction",
            ),
            (
                "Y used moment capacity at supplied Pu",
                y_capacity.used_moment_capacity_kn_m,
                "kN·m",
                "Raw axial root plus any explicitly selected conservative restriction",
            ),
            (
                "Raw X axial-root capacity",
                x_capacity.state.moment_kn_m,
                "kN·m",
                "Before any conservative-domain restriction",
            ),
            (
                "Raw Y axial-root capacity",
                y_capacity.state.moment_kn_m,
                "kN·m",
                "Before any conservative-domain restriction",
            ),
            (
                "Explicit X conservative reduction",
                x_capacity.conservative_reduction_kn_m,
                "kN·m",
                "Zero in direct mode; never a capacity increase",
            ),
            (
                "Explicit Y conservative reduction",
                y_capacity.conservative_reduction_kn_m,
                "kN·m",
                "Zero in direct mode; never a capacity increase",
            ),
            ("Longitudinal steel area", ast, "mm²", "Declared cage; corners counted once"),
            (
                "Uniform compression endpoint",
                n_to_kn(kernel.compression_endpoint_n),
                "kN",
                "39.1 uniform strain; NOT the 39.3 member formula or load permission",
            ),
            ("Puz alpha normaliser", puz, "kN", "39.6; NOT an axial capacity"),
            (
                "Biaxial exponent alpha",
                alpha,
                "1",
                "39.6 exact interpolation between sourced endpoints",
            ),
            (
                "Minimum eccentricity for X bending",
                ex,
                "mm",
                "25.4; unsupported length and y depth",
            ),
            (
                "Minimum eccentricity for Y bending",
                ey,
                "mm",
                "25.4; unsupported length and x width",
            ),
            (
                "Maximum load-contour utilisation",
                max(case.utilisation for case in load_cases),
                "1",
                "Worst of actual and two separate minimum-eccentricity cases",
            ),
            (
                "X axial residual",
                x_capacity.axial_residual_n,
                "N",
                "Signed numerical equilibrium error, not structural utilisation",
            ),
            (
                "Y axial residual",
                y_capacity.axial_residual_n,
                "N",
                "Signed numerical equilibrium error, not structural utilisation",
            ),
        )
    )
    usage = tracker.snapshot()
    warnings = [
        usage.warning,
        "DRAFT: must be reviewed and sealed by a licensed structural engineer.",
    ]
    if not all(curve.sampled_convex for curve in curves):
        if restricted:
            warnings.append(
                "RAW CURVE NONCONVEXITY: the explicitly selected conservative convex-domain route "
                "is used. Its inward-half-plane bound can only reduce the direct same-Pu root "
                "capacity. Raw curves and each reduction remain in this result; no convex hull."
            )
        else:
            warnings.append(
                "NUMERICAL VERIFICATION FAILED: direct strain-compatible curve has local nonconvex "
                "turns. Raw capacities are diagnostic only for this failed run. No hull, smoothing "
                "or automatic method change was applied."
            )
    result = ColumnAssessmentResult(
        kind="DRAFT_COLUMN_INTERACTION",
        analysis_revision="column-interaction-draft-v1",
        engine_version=__version__,
        building_design_available=False,
        complete_member_design_available=False,
        verified_code_compliance=False,
        inputs=request,
        bars=bars,
        parameters=parameters,
        x_capacity=x_capacity,
        y_capacity=y_capacity,
        curves=curves,
        load_cases=tuple(load_cases),
        quantities=quantities,
        checks=tuple(checks),
        code_usage=usage,
        status="DRAFT_COLUMN_CHECKS_PASS"
        if all(check.ok for check in checks)
        else "REVISE_SECTION",
        warnings=tuple(warning for warning in warnings if warning),
        limitations=(
            (
                "One supplied symmetric rectangular perimeter cage, outside lap zones; "
                "no automatic bar sizing or section enlargement."
            ),
            (
                "Concrete uses sourced 0.67/1.5, not the existing beam module's rounded "
                "0.446 convention. Steel is the declared representative cold-worked "
                "curve, not an inferred TMT curve."
            ),
            (
                "Plane sections; unconfined concrete tension ignored; discrete steel "
                "areas replace concrete at their centroids. No confined strength "
                "enhancement."
            ),
            (
                "Short in BOTH planes, based on externally supplied effective lengths. "
                "No effective-length determination, frame stability, slenderness "
                "magnification or P-delta analysis."
            ),
            (
                "Minimum eccentricity is checked one axis at a time while retaining the "
                "other actual moment. No simultaneous minimum eccentricities are "
                "silently added."
            ),
            (
                "39.6 load-contour approximation; uniaxial strain-compatible capacities "
                "at identical Pu, not an exact biaxial fibre surface. Puz is only an "
                "exponent normaliser."
            ),
            (
                "Uniform compression and tension endpoints are mathematical diagnostics. "
                "Minimum eccentricity prevents concentric member approval; "
                "tension-member design is not supported."
            ),
            (
                "No shear, ties, confinement, cover/fire/durability, clear-spacing "
                "adequacy, lap, anchorage, SCWB or joint checks. Longitudinal checks "
                "alone are NOT complete detailing."
            ),
            (
                "No building analysis, load combinations, seismic design or construction "
                "schedule. Current amendments and controlled-code compliance remain "
                "unverified."
            ),
            (
                "Display curves are sampled; the raw axial root is solved directly. The explicit "
                "conservative mode also intersects inward half-planes of a denser material-"
                "transition sample, not an outer convex hull. Used capacity cannot exceed the "
                "direct same-Pu root."
            ),
            (
                "Verification is numerical, not a proof for all material/cage inputs. Raw "
                "nonconvexity remains visible. The conservative domain is an extra software "
                "restriction, not an IS-code factor. Plot interpolation cannot approve a demand; "
                "the sampled inner polygon is not proven inside the exact locus at every Pu."
            ),
        ),
    )
    return ColumnAssessmentRun(result=result, result_hash=content_hash(result))
