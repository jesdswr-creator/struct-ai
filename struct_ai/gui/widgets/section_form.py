"""Schema-driven native input widgets; parsing/calculation stay in engine_service. Units: labels."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QLineEdit,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from struct_ai.gui.widgets.primitives import Card, label
from struct_ai.services import engine_service


class SectionForm(QWidget):
    """
    Editable text and explicit choices, never numeric clamping or a parallel validator. Units:
    labels.
    """

    edited = Signal(str)

    def __init__(self, tool_id: str, parent: QWidget | None = None) -> None:
        """
        Create actual controls from immutable service metadata with no sample defaults. Units:
        labels.
        """
        super().__init__(parent)
        self.tool_id = tool_id
        self.fields: dict[str, QLineEdit | QComboBox] = {}
        self._loading = False
        self._nullable: list[tuple[QComboBox, QWidget]] = []
        self._conditional: list[tuple[str, tuple[str, ...], QWidget]] = []
        self.setAccessibleName("Explicit section calculation inputs")
        self.setMinimumWidth(320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        root = engine_service.section_form_definition(tool_id)
        layout.addWidget(self._object(root, root=True))
        layout.addStretch()
        self.set_fields(engine_service.blank_section_form(tool_id))

    def _changed(self, path: str) -> None:
        """Invalidate presentation state; no interpretation of the entered numbers. Units: none."""
        if self._loading:
            return
        self._refresh_conditions()
        for field in self.fields.values():
            if field.property("invalid"):
                field.setProperty("invalid", False)
                field.style().unpolish(field)
                field.style().polish(field)
        self.edited.emit(path)

    def _refresh_conditions(self) -> None:
        """Show only the explicitly selected schema branch; preserve inactive draft text."""
        for path, choices, content in self._conditional:
            selector = self.fields.get(path)
            content.setVisible(
                isinstance(selector, QComboBox) and selector.currentData() in choices
            )

    def _combo(self, path: str, title: str, choices: tuple[tuple[str, str], ...]) -> QComboBox:
        """Start at a non-value prompt; booleans/null are explicit selections. Units: labels."""
        combo = QComboBox()
        combo.setObjectName("field." + path)
        combo.setAccessibleName(title)
        combo.setMinimumContentsLength(10)
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.addItem("Choose…", "")
        for value, text in choices:
            combo.addItem(text, value)
        combo.currentIndexChanged.connect(lambda _index: self._changed(path))
        self.fields[path] = combo
        return combo

    def _presence(self, node: Any, content: QWidget) -> QWidget:
        """
        Optional values are explicitly None or Supplied; inactive text is retained as a draft.
        Units: none.
        """
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        combo = self._combo(
            node.path + "?presence",
            node.label + ", applicability",
            (("null", "None / N/A"), ("value", "Supplied")),
        )
        combo.setToolTip(node.hint or "Choose an explicit null or supply the required details.")
        layout.addWidget(combo)
        layout.addWidget(content)
        combo.currentIndexChanged.connect(
            lambda _index: content.setVisible(combo.currentData() == "value")
        )
        self._nullable.append((combo, content))
        content.hide()
        return holder

    def _object(self, node: Any, *, root: bool = False) -> QWidget:
        """
        Render grouped geometry/material/reinforcement controls, not a JSON editor. Units:
        labels.
        """
        card = Card()
        card.content.setSpacing(10)
        card.content.addWidget(
            label("Basis & actions" if root else node.label, "subtitle", wrap=True)
        )
        if node.hint:
            card.content.addWidget(label(node.hint, "caption", wrap=True))
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        index = 0
        objects = []
        for child in node.children:
            if child.kind == "object":
                objects.append(child)
                continue
            cell = self._field(child)
            # Long declarations and references need the full width, not clipped combos.
            full_width = (
                child.kind == "constant"
                or (
                    self.tool_id.startswith("ductile_")
                    and child.kind in ("text", "boolean", "choice")
                )
                or child.path.endswith(
                    (
                        "calculation_label",
                        "source_basis",
                        "acknowledge_unverified",
                        "external_calculation_reference",
                        "reinforcement_policy",
                        "method",
                        "arrangement",
                    )
                )
            )
            if full_width:
                if index % 2:
                    index += 1
                grid.addWidget(cell, index // 2, 0, 1, 2, Qt.AlignmentFlag.AlignTop)
                index += 2
            else:
                grid.addWidget(cell, index // 2, index % 2, Qt.AlignmentFlag.AlignTop)
                index += 1
        layout.addLayout(grid)
        for child in objects:
            layout.addWidget(self._object(child))
        card.content.addWidget(self._presence(node, content) if node.nullable else content)
        return card

    def _field(self, node: Any) -> QWidget:
        """
        Construct text/choice controls; never derive a strength, action or other code value.
        Units: labels.
        """
        cell = QWidget()
        if node.active_when is not None:
            self._conditional.append((*node.active_when, cell))
            cell.hide()
        layout = QVBoxLayout(cell)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        heading = label(node.label, "caption", wrap=True)
        layout.addWidget(heading)
        if node.kind == "constant":
            value = label(
                engine_service.section_choice_label(str(node.constant)), "fixed", wrap=True
            )
            value.setToolTip(f"Fixed tool convention, shown explicitly: {node.constant}")
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            layout.addWidget(value)
            return cell
        if node.kind in ("choice", "boolean"):
            choices = (
                (("true", "Yes"), ("false", "No"))
                if node.kind == "boolean"
                else tuple(
                    (value, engine_service.section_choice_label(value)) for value in node.choices
                )
            )
            control = self._combo(node.path, node.label, choices)
        else:
            control = QLineEdit()
            control.setObjectName("field." + node.path)
            control.setAccessibleName(node.label)
            control.setPlaceholderText(
                "Required text" if node.kind == "text" else "Enter explicit value"
            )
            control.textChanged.connect(lambda _text: self._changed(node.path))
            self.fields[node.path] = control
        heading.setBuddy(control)
        control.setToolTip(
            node.hint or "Explicit input; strict validation is performed by the service."
        )
        layout.addWidget(self._presence(node, control) if node.nullable else control)
        if node.hint and (
            self.tool_id.startswith("ductile_")
            or node.path.endswith(
                ("source_basis", "acknowledge_unverified", "axial_force_kn", "method")
            )
        ):
            layout.addWidget(label(node.hint, "caption", wrap=True))
        return cell

    def values(self) -> dict[str, str]:
        """
        Return exact entered text/identifiers, including inactive draft fields. Units:
        unchanged.
        """
        return {
            key: control.text() if isinstance(control, QLineEdit) else control.currentData()
            for key, control in self.fields.items()
        }

    def set_fields(self, fields: dict[str, str]) -> None:
        """
        Restore explicit draft text without emitting a cascade or silently coercing unknown
        choices. Units: source.
        """
        if set(fields) != set(self.fields):
            raise ValueError("Draft field keys do not match the current form")
        self._loading = True
        try:
            for key, text in fields.items():
                control = self.fields[key]
                if isinstance(control, QLineEdit):
                    control.setText(text)
                    control.setCursorPosition(0)
                else:
                    index = control.findData(text)
                    if index < 0:
                        control.addItem("Invalid saved choice · " + text, text)
                        index = control.count() - 1
                    control.setCurrentIndex(index)
            for combo, content in self._nullable:
                content.setVisible(combo.currentData() == "value")
            self._refresh_conditions()
        finally:
            self._loading = False

    def highlight_error(self, error: dict[str, Any]) -> None:
        """
        Focus a service-named offending field; keep complete context in the error dialog. Units:
        none.
        """
        value = error.get("value")
        path = value.get("field") if isinstance(value, dict) else None
        limits = error.get("limit")
        if path is None and isinstance(limits, list) and limits:
            location = limits[0].get("loc", ()) if isinstance(limits[0], dict) else ()
            path = ".".join(str(part) for part in location)
        field = self.fields.get(path)
        if field is None:
            return
        field.setProperty("invalid", True)
        field.style().unpolish(field)
        field.style().polish(field)
        field.setFocus()
        parent = field.parentWidget()
        while parent is not None:
            if isinstance(parent, QScrollArea):
                parent.ensureWidgetVisible(field)
                break
            parent = parent.parentWidget()
