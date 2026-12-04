"""Independent footing fixtures/reference arithmetic; no production design function is used.

NPTEL CE IIT Kharagpur, lessons 28/29, Problem 2 (public teaching draft):
https://archive.nptel.ac.in/content/storage2/courses/105105104/pdf/m11l29.pdf
The axial/geometry example is retained. SLS uses explicit normal RC density 25, dry soil 20
and excludes column footprint; this is NOT the example's inconsistent printed Step-4 total.
No reproduced SP16 table is used as an oracle. Constitutive integral below is independent
rational integration of the existing declared 0.446 fck / 0.002 / 0.0035 convention.
"""

from __future__ import annotations

from decimal import Decimal, localcontext
from fractions import Fraction as F


def axial_pad() -> dict:
    return {
        "operation": "SQUARE_FOOTING",
        "calculation_label": "SAMPLE — NPTEL L29 P2 axial geometry; explicit weight convention",
        "source_basis": "PUBLIC_TEACHING_DRAFT",
        "acknowledge_unverified": True,
        "column": {
            "service_compression_kn": 1500.0,
            "factored_compression_kn": 2250.0,
            "width_x_mm": 400.0,
            "depth_y_mm": 400.0,
            "reaction_reference": "SAMPLE NPTEL L29 P2; explicit Pu, not factored by app",
        },
        "soil": {
            "allowable_bearing_pressure_kpa": 250.0,
            "bearing_basis": "GROSS_ALLOWABLE",
            "founding_depth_mm": 1000.0,
            "dry_soil_unit_weight_kn_m3": 20.0,
            "geotechnical_report_reference": "SAMPLE only; no site report; declared gross basis",
        },
        "provision": {
            "thickness_mm": 610.0,
            "available_square_width_mm": 2700.0,
            "concrete_grade": "M20",
            "steel_grade": "Fe415",
            "cover_mm": 50.0,
            "bar_diameter_mm": 16.0,
            "nominal_maximum_aggregate_mm": 20.0,
        },
        "axial_only_dry_isolated_scope_confirmed": True,
        "scope": "SQUARE_UNIFORM_PAD_CENTERED_COLUMN_NO_MOMENT_SHEAR_UPLIFT_OR_GROUNDWATER",
    }


def integrated_required_area(moment_n_mm: float, width_mm: float, d_mm: float) -> float:
    """Independent 50-digit root; M20/Fe415 fixture only. No production catalogue access."""
    # y/x=t. Plateau 0..(1-r), then 2(1-t)/r - ((1-t)/r)^2; integrate 1 and t.
    r = F(4, 7)
    a = F(446, 1000) * 20 * (1 - r / 3)
    b = F(446, 1000) * 20 * (F(1, 2) - r / 3 + r**2 / 12)
    with localcontext() as context:
        context.prec = 50
        ad, bd = (Decimal(v.numerator) / Decimal(v.denominator) for v in (a, b))
        m, width, d = map(lambda v: Decimal(str(v)), (moment_n_mm, width_mm, d_mm))
        x = (ad * d - ((ad * d) ** 2 - 4 * bd * m / width).sqrt()) / (2 * bd)
        fy_design = Decimal(415) / Decimal("1.15")
        return float(ad * width * x / fy_design)
