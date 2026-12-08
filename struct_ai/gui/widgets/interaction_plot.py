"""Native, accessible views of returned P-M coordinates; no engineering calculation. Units: SI."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QSplitter,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from struct_ai.gui.theme.tokens import PALETTES, ThemeName


class CurveCoordinatesModel(QAbstractTableModel):
    """Accessible numeric equivalent of the plotted service points. Units: kN and kN m."""

    def __init__(self) -> None:
        super().__init__()
        self.points: tuple[Any, ...] = ()

    def set_points(self, points: tuple[Any, ...]) -> None:
        self.beginResetModel()
        self.points = points
        self.endResetModel()

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.points)

    def columnCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else 3

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or index.row() >= len(self.points):
            return None
        point = self.points[index.row()]
        values = (index.row() + 1, point.axial_force_kn, point.moment_kn_m)
        value = values[index.column()]
        if role == Qt.ItemDataRole.DisplayRole:
            return str(value) if index.column() == 0 else format(value, ".9g")
        if role in (Qt.ItemDataRole.ToolTipRole, Qt.ItemDataRole.AccessibleTextRole):
            return repr(value)
        if role == Qt.ItemDataRole.UserRole:
            return value
        return None

    def headerData(
        self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole
    ) -> Any:
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return ("Point", "Compression (kN)", "Moment (kN·m)")[section]
        return super().headerData(section, orientation, role)


class CurveCanvas(QWidget):
    """Draw an unchanged polyline and actual-action projection. Units: SI."""

    def __init__(self) -> None:
        super().__init__()
        self.theme: ThemeName = "light"
        self.setMinimumSize(240, 140)
        self.setAccessibleName("Returned signed P-M curve; exact values in the coordinate table")
        self.points: tuple[Any, ...] = ()
        self.demand: tuple[float, float] | None = None

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        colours = PALETTES[self.theme]
        text = QColor(colours.text)
        painter.fillRect(self.rect(), QColor(colours.surface))
        painter.setPen(text)
        if not self.points or self.demand is None:
            painter.drawText(
                self.rect(), Qt.AlignmentFlag.AlignCenter, "Run a column assessment for P-M curves"
            )
            return
        rect = QRectF(62, 25, self.width() - 84, self.height() - 76)
        moment_extent = max(abs(p.moment_kn_m) for p in self.points)
        moment_extent = max(moment_extent, abs(self.demand[1])) * 1.12
        low = min(p.axial_force_kn for p in self.points)
        high = max(max(p.axial_force_kn for p in self.points), self.demand[0])
        span = high - low
        low, high = low - 0.06 * span, high + 0.06 * span

        def location(p: float, m: float) -> QPointF:
            return QPointF(
                rect.center().x() + m / moment_extent * rect.width() / 2,
                rect.bottom() - (p - low) / (high - low) * rect.height(),
            )

        grid = QColor(text)
        grid.setAlpha(55)
        painter.setPen(QPen(grid, 1))
        ticks = 3 if self.height() < 190 else 5
        for i in range(ticks):
            axial = low + (high - low) * i / (ticks - 1)
            y = location(axial, 0).y()
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            painter.setPen(text)
            painter.drawText(
                QRectF(0, y - 10, 56, 20),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                format(axial, ".4g"),
            )
            painter.setPen(QPen(grid, 1))
        painter.setPen(QPen(text, 1))
        painter.drawLine(location(low, 0), location(high, 0))
        painter.drawLine(location(0, -moment_extent), location(0, moment_extent))
        path = QPainterPath()
        path.moveTo(location(self.points[0].axial_force_kn, self.points[0].moment_kn_m))
        for point in self.points[1:]:
            path.lineTo(location(point.axial_force_kn, point.moment_kn_m))
        painter.setPen(QPen(QColor(colours.accent), 2.4))
        painter.drawPath(path)
        marker = location(*self.demand)
        painter.setPen(QPen(text, 2.4))
        painter.drawLine(marker + QPointF(-5, -5), marker + QPointF(5, 5))
        painter.drawLine(marker + QPointF(-5, 5), marker + QPointF(5, -5))
        painter.setPen(text)
        painter.drawText(QRectF(4, 0, self.width() - 8, 22), "Compression P (kN)")
        for value in (-moment_extent, 0, moment_extent):
            x = location(0, value).x()
            painter.drawText(
                QRectF(x - 34, rect.bottom() + 4, 68, 22),
                Qt.AlignmentFlag.AlignCenter,
                format(value, ".4g"),
            )
        painter.drawText(
            QRectF(0, self.height() - 25, self.width(), 22),
            Qt.AlignmentFlag.AlignCenter,
            "Signed moment (kN·m)  ·  cross = actual action",
        )


class InteractionPlot(QWidget):
    """Axis selector, exact numeric table and plot; all data comes from the service result."""

    def __init__(self) -> None:
        super().__init__()
        self.result: Any | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        row = QHBoxLayout()
        axis_label = QLabel("Axis")
        self.axis = QComboBox()
        self.axis.setAccessibleName("Column interaction axis")
        self.axis.addItems(("X · bending through y depth", "Y · bending through x width"))
        axis_label.setBuddy(self.axis)
        row.addWidget(axis_label)
        row.addWidget(self.axis, 1)
        layout.addLayout(row)
        source_row = QHBoxLayout()
        source_label = QLabel("Display")
        self.source = QComboBox()
        self.source.setAccessibleName(
            "Column curve data source; does not change calculation method"
        )
        self.source.addItem("Raw strain curve · diagnostic", "raw")
        self.source.addItem("Inner convex polygon · conservative", "conservative")
        source_label.setBuddy(self.source)
        source_row.addWidget(source_label)
        source_row.addWidget(self.source, 1)
        layout.addLayout(source_row)
        self.note = QLabel("Axis projections are not a biaxial pass; inspect the checks.")
        self.note.setWordWrap(True)
        self.note.setAccessibleName("Column curve diagnostics and limitations")
        layout.addWidget(self.note)
        self.canvas = CurveCanvas()
        self.model = CurveCoordinatesModel()
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setAccessibleName("Exact returned interaction coordinates in kN and kN metres")
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setMinimumHeight(80)
        split = QSplitter(Qt.Orientation.Vertical)
        split.setAccessibleName("Column curve and numeric coordinates divider")
        split.addWidget(self.canvas)
        split.addWidget(self.table)
        split.setSizes([220, 110])
        split.setStretchFactor(0, 2)
        split.setStretchFactor(1, 1)
        layout.addWidget(split, 1)
        self.axis.currentIndexChanged.connect(self._refresh)
        self.source.currentIndexChanged.connect(self._refresh)

    def set_theme(self, theme: ThemeName) -> None:
        """Canvas colours use the same tested tokens, not Qt's unrelated default Base role."""
        self.canvas.theme = theme
        self.canvas.update()

    def set_run(self, run: Any | None) -> None:
        self.result = (
            run.result
            if run is not None and run.result.kind == "DRAFT_COLUMN_INTERACTION"
            else None
        )
        self.source.setCurrentIndex(
            1
            if self.result is not None
            and self.result.inputs.method.startswith("CONSERVATIVE_CONVEX_DOMAIN")
            else 0
        )
        self._refresh()

    def _refresh(self) -> None:
        if self.result is None:
            self.model.set_points(())
            self.canvas.points = ()
            self.canvas.demand = None
            self.note.setText("No current column result. Run the explicit input first.")
            self.note.setToolTip("")
            self.note.setAccessibleDescription("")
        else:
            curve = self.result.curves[self.axis.currentIndex()]
            inner = self.source.currentData() == "conservative"
            points = curve.conservative_coordinates if inner else curve.coordinates
            self.model.set_points(points)
            self.canvas.points = points
            inputs = self.result.inputs
            moment = (
                inputs.factored_moment_x_kn_m
                if curve.axis == "X"
                else inputs.factored_moment_y_kn_m
            )
            self.canvas.demand = (inputs.factored_compression_kn, moment)
            capacity = self.result.x_capacity if curve.axis == "X" else self.result.y_capacity
            self.note.setText(
                (
                    "Raw convexity passed. "
                    if curve.sampled_convex
                    else "RAW NONCONVEXITY retained. "
                )
                + "Axis projections are not a biaxial pass; see Checks."
            )
            details = (
                f"{curve.verification_point_count} positive-branch verification points. "
                f"Used/raw capacity: {capacity.used_moment_capacity_kn_m!r} / "
                f"{capacity.state.moment_kn_m!r} kN·m. No inflated hull. "
                "Display coordinates are not a design lookup chart; run each load case."
            )
            self.note.setToolTip(details)
            self.note.setAccessibleDescription(details)
        self.canvas.update()
