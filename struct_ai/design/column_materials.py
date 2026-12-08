"""Column strain regimes and exact linear-strain strip integration. Units: N, mm, N/mm²."""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import pairwise

from struct_ai.codes.registry import CodeRegistry, CodeUseTracker
from struct_ai.exceptions import CodeDataError


class ColumnData:
    """Track every column coefficient; no remembered numerical fallbacks. Units: per record."""

    def __init__(self, registry: CodeRegistry, tracker: CodeUseTracker) -> None:
        self.registry, self.tracker = registry, tracker

    def number(self, key: str, units: str = "1") -> float:
        """Require a positive column datum in the named units. Units: `units`."""
        value = self.registry.require(
            "is456_2000.columns." + key, self.tracker, expected_units=units
        )
        if value <= 0:
            raise CodeDataError(
                "Nonpositive column code datum.",
                clause="CODE DATA DOMAIN: is456_2000.columns." + key,
                value=value,
                limit={"positive": True, "units": units},
            )
        return value


@dataclass(frozen=True)
class ColumnConcrete:
    """Unconfined ULS law with 39.1 axial strain restriction. Units: N/mm² and strain."""

    peak_factor: float
    peak_stress: float
    plateau: float
    ultimate: float
    axial_ultimate: float
    least_multiplier: float

    @classmethod
    def load(cls, data: ColumnData, fck: float) -> ColumnConcrete:
        """Use 0.67 / 1.5 from sourced records, not the beam's rounded 0.446. Units: N/mm²."""
        factor = data.number("concrete.in_situ_factor") / data.number("concrete.partial_factor")
        law = cls(
            peak_factor=factor,
            peak_stress=factor * fck,
            plateau=data.number("concrete.plateau_strain"),
            ultimate=data.number("concrete.bending_ultimate_strain"),
            axial_ultimate=data.number("concrete.axial_ultimate_strain"),
            least_multiplier=data.number("concrete.least_strain_multiplier"),
        )
        if (
            law.plateau >= law.ultimate
            or not math.isclose(
                law.ultimate / (1 + law.least_multiplier), law.axial_ultimate, rel_tol=1e-12
            )
            or law.plateau != law.axial_ultimate
        ):
            raise CodeDataError(
                "Inconsistent column concrete strains; neither regime was substituted.",
                clause="IS 456:2000 38.1 / 39.1 — public-draft data consistency",
                value=law.__dict__,
                limit="compatible axial, bending and all-compression strain endpoints",
            )
        return law

    def edge_strains(self, depth_over_na: float) -> tuple[float, float]:
        """q=D/x; q=0 is uniform compression, q>1 has a tension region. Units: strain."""
        if not math.isfinite(depth_over_na) or depth_over_na < 0:
            raise ValueError("Depth/neutral-axis ratio must be finite and nonnegative")
        if depth_over_na == 0:
            return self.axial_ultimate, self.axial_ultimate
        if depth_over_na <= 1:
            high = self.ultimate / (1 + self.least_multiplier * (1 - depth_over_na))
        else:
            high = self.ultimate
        return high, high * (1 - depth_over_na)

    def stress(self, strain: float) -> float:
        """Compression-positive parabola/plateau, zero concrete tension. Units: N/mm²."""
        if not math.isfinite(strain) or strain > self.ultimate:
            raise ValueError("Concrete strain is outside the finite constitutive domain")
        if strain <= 0:
            return 0.0
        if strain >= self.plateau:
            return self.peak_stress
        r = strain / self.plateau
        return self.peak_stress * r * (2 - r)

    def integrals(self, depth: float, high: float, low: float) -> tuple[float, float]:
        """Exact integrals of stress and stress*z for a linear strain profile. Units: N/mm, N.

        This is not the beam's ultimate-strain-only strip formula. Segment at the zero
        and plateau strains. Integrate a midpoint-centred polynomial to avoid subtracting
        nearly equal large antiderivatives in near-uniform compression. z starts at the
        highly compressed face; width is deliberately not included.
        """
        if not all(math.isfinite(v) for v in (depth, high, low)) or depth <= 0 or high < low:
            raise ValueError("Finite positive depth and ordered finite edge strains required")
        self.stress(high)  # validates the upper strain; negative profiles integrate to zero.
        gradient = (high - low) / depth
        boundaries = [0.0, depth]
        if gradient > 0:
            for strain in (0.0, self.plateau):
                z = (high - strain) / gradient
                if 0 < z < depth:
                    boundaries.append(z)
        boundaries.sort()
        forces, moments = [], []
        for a, b in pairwise(boundaries):
            length, mid = b - a, (a + b) / 2
            strain_mid = high - gradient * mid
            if strain_mid <= 0:
                continue
            if strain_mid >= self.plateau:
                force = self.peak_stress * length
                first = force * mid
            else:
                r, slope = strain_mid / self.plateau, -gradient / self.plateau
                force = self.peak_stress * ((2 * r - r * r) * length - slope**2 * length**3 / 12)
                first = mid * force + self.peak_stress * (2 - 2 * r) * slope * length**3 / 12
            forces.append(force)
            moments.append(first)
        return math.fsum(forces), math.fsum(moments)
