"""Native explicit-review table; selection is not consent to engineering design. Units: source."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal


class ProposalTableModel(QAbstractTableModel):
    """Check-state delegates only, no per-cell widgets or automatic row selection. Units: source."""

    selection_changed = Signal()
    HEADERS = ("Use", "Field", "Before", "Proposed", "Exact user quote")

    def __init__(self) -> None:
        super().__init__()
        self.proposals: tuple[Any, ...] = ()
        self.selected: set[str] = set()

    def set_proposals(self, proposals: tuple[Any, ...]) -> None:
        """Every new review starts unchecked; never carry consent across requests. Units: source."""
        self.beginResetModel()
        self.proposals, self.selected = proposals, set()
        self.endResetModel()
        self.selection_changed.emit()

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.proposals)

    def columnCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.HEADERS)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not 0 <= index.row() < len(self.proposals):
            return None
        row = self.proposals[index.row()]
        if role == Qt.ItemDataRole.CheckStateRole and index.column() == 0:
            return Qt.CheckState.Checked if row.path in self.selected else Qt.CheckState.Unchecked
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.UserRole):
            return ("", row.path, row.before or "(blank)", row.value, row.quote)[index.column()]
        if role == Qt.ItemDataRole.ToolTipRole:
            return (
                f"{row.path}\nBefore: {row.before!r}\nProposed: {row.value!r}\n"
                f"Your quote: {row.quote}"
            )
        if role == Qt.ItemDataRole.AccessibleTextRole:
            return ("Selected" if row.path in self.selected else "Not selected") + ": " + row.path
        return None

    def flags(self, index: QModelIndex) -> Qt.ItemFlag:
        flags = super().flags(index)
        return flags | Qt.ItemFlag.ItemIsUserCheckable if index.column() == 0 else flags

    def setData(self, index: QModelIndex, value: Any, role: int = Qt.ItemDataRole.EditRole) -> bool:
        if (
            not index.isValid()
            or not 0 <= index.row() < len(self.proposals)
            or index.column() != 0
            or role != Qt.ItemDataRole.CheckStateRole
        ):
            return False
        if value not in (
            Qt.CheckState.Checked,
            Qt.CheckState.Unchecked,
            Qt.CheckState.Checked.value,
            Qt.CheckState.Unchecked.value,
        ):
            return False
        path = self.proposals[index.row()].path
        if value in (Qt.CheckState.Checked, Qt.CheckState.Checked.value):
            self.selected.add(path)
        else:
            self.selected.discard(path)
        self.dataChanged.emit(index, index, [Qt.ItemDataRole.CheckStateRole])
        self.selection_changed.emit()
        return True

    def select_all(self) -> None:
        """Only the explicit Select all button may check all proposed fields. Units: none."""
        self.selected = {row.path for row in self.proposals}
        if self.proposals:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(len(self.proposals) - 1, 0),
                [Qt.ItemDataRole.CheckStateRole],
            )
        self.selection_changed.emit()

    def headerData(
        self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole
    ) -> Any:
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return super().headerData(section, orientation, role)


class ProbeTableModel(QAbstractTableModel):
    """Read-only fixed-prompt observations, never editable assistant proposals. Units: seconds."""

    HEADERS = ("Case", "Result", "Tool", "Seconds", "Observed")

    def __init__(self) -> None:
        super().__init__()
        self.outcomes: tuple[Any, ...] = ()

    def set_outcomes(self, outcomes: tuple[Any, ...]) -> None:
        """Replace complete suite only; a partial run is not shown as a passing report."""
        self.beginResetModel()
        self.outcomes = outcomes
        self.endResetModel()

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.outcomes)

    def columnCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.HEADERS)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not 0 <= index.row() < len(self.outcomes):
            return None
        outcome = self.outcomes[index.row()]
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.UserRole):
            return (
                outcome.case_id,
                "PASS" if outcome.passed else "FAIL",
                outcome.tool_id,
                f"{outcome.seconds:.3f}",
                outcome.reason,
            )[index.column()]
        if role in (Qt.ItemDataRole.ToolTipRole, Qt.ItemDataRole.AccessibleTextRole):
            return (
                f"{outcome.case_id}: {'PASS' if outcome.passed else 'FAIL'}. "
                f"{outcome.reason}; {outcome.seconds:.3f} seconds."
            )
        return None

    def headerData(
        self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole
    ) -> Any:
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return super().headerData(section, orientation, role)
