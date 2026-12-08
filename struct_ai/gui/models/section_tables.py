"""
Read-only views of returned section quantities and checks; no design calculations. Units: rows.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor

from struct_ai.gui.theme.tokens import PALETTES


class SectionChecksModel(QAbstractTableModel):
    """
    Exact CheckResult rows, with visible clauses and source-provided verdicts. Units: row-
    specific.
    """

    HEADERS = (
        "Check",
        "Demand",
        "Capacity / provided",
        "Ratio",
        "Units",
        "Status",
        "Pass rule",
        "Clause",
    )

    def __init__(self) -> None:
        super().__init__()
        self.checks: tuple[Any, ...] = ()
        self.theme = "light"

    def set_checks(self, checks: tuple[Any, ...]) -> None:
        self.beginResetModel()
        self.checks = checks
        self.endResetModel()

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.checks)

    def columnCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.HEADERS)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or index.row() >= len(self.checks):
            return None
        check = self.checks[index.row()]
        row = (
            check.name,
            check.demand,
            check.capacity,
            check.ratio,
            check.units,
            check.ok,
            "< (strict)" if getattr(check, "comparison", "LE") == "LT" else "≤ (inclusive)",
            check.clause,
        )
        value = row[index.column()]
        if role == Qt.ItemDataRole.UserRole:
            return value
        if role == Qt.ItemDataRole.ToolTipRole:
            return (
                f"{check.clause}\nDemand: {check.demand!r}\nCapacity: {check.capacity!r}\n"
                f"Ratio: {check.ratio!r}\nUnits: {check.units}\n"
                + (
                    "Pass rule: demand < capacity (STRICT); equality fails even at ratio 1."
                    if getattr(check, "comparison", "LE") == "LT"
                    else "Pass rule: demand <= capacity (inclusive)."
                )
                + (
                    "\nVerdict is the returned service check, not recomputed "
                    "from rounded display values."
                )
            )
        if role == Qt.ItemDataRole.DisplayRole:
            if index.column() == 5:
                return "PASS" if check.ok else "FAIL"
            return format(value, ".8g") if isinstance(value, float) else value
        if role == Qt.ItemDataRole.ForegroundRole and index.column() == 5:
            palette = PALETTES[self.theme]
            return QColor(palette.success if check.ok else palette.danger)
        return None

    def headerData(
        self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole
    ) -> Any:
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.HEADERS[section]
        return super().headerData(section, orientation, role)


class ReturnedQuantitiesModel(QAbstractTableModel):
    """Display only values already present in the service payload. Units: copied labels."""

    HEADERS = ("Returned quantity", "Value", "Units", "Source / basis")

    def __init__(self) -> None:
        super().__init__()
        self.rows: tuple[tuple[str, float, str, str], ...] = ()

    def set_run(self, run: Any | None) -> None:
        self.beginResetModel()
        if run is None:
            self.rows = ()
        elif run.result.kind in (
            "DRAFT_BEAM_COMPONENT_CHECKS",
            "DRAFT_COLUMN_INTERACTION",
            "DRAFT_DUCTILE_COMPONENT_CHECKS",
            "DRAFT_SQUARE_FOOTING_CHECKS",
            "DRAFT_COLUMN_FOOTING_TRANSFER",
        ):
            self.rows = tuple((q.name, q.value, q.units, q.basis) for q in run.result.quantities)
        else:
            result = run.result
            self.rows = (
                (
                    "Top steel area",
                    result.reinforcement.top_mm2,
                    "mm²",
                    "Returned continuous area; not selected bars",
                ),
                (
                    "Bottom steel area",
                    result.reinforcement.bottom_mm2,
                    "mm²",
                    "Returned continuous area; not selected bars",
                ),
                (
                    "Moment capacity",
                    result.section.moment_capacity_kn_m,
                    "kN·m",
                    "Returned strain-compatible section state",
                ),
                (
                    "Effective depth",
                    result.section.effective_depth_mm,
                    "mm",
                    "Returned active bending-face geometry",
                ),
                (
                    "Neutral-axis depth",
                    result.section.neutral_axis_mm,
                    "mm",
                    "Returned equilibrium solution",
                ),
                (
                    "Limiting neutral-axis depth",
                    result.limits.xu_max_mm,
                    "mm",
                    "Returned strain-derived limit",
                ),
                (
                    "Effective flange width",
                    result.section.effective_flange_width_mm,
                    "mm",
                    "Returned selected flange rule",
                ),
                (
                    "Minimum tension steel",
                    result.limits.minimum_tension_steel_mm2,
                    "mm²",
                    "Returned minimum check limit",
                ),
                (
                    "Maximum tension steel",
                    result.limits.maximum_tension_steel_mm2,
                    "mm²",
                    "Returned maximum using overall D",
                ),
            )
        self.endResetModel()

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.rows)

    def columnCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.HEADERS)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or index.row() >= len(self.rows):
            return None
        value = self.rows[index.row()][index.column()]
        if role == Qt.ItemDataRole.DisplayRole:
            return format(value, ".9g") if isinstance(value, float) else value
        if role == Qt.ItemDataRole.UserRole:
            return value
        if role == Qt.ItemDataRole.ToolTipRole:
            return str(value) if not isinstance(value, float) else repr(value)
        return None

    def headerData(
        self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole
    ) -> Any:
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.HEADERS[section]
        return super().headerData(section, orientation, role)
