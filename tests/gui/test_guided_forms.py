"""Real Qt progressive disclosure; navigation must not edit inputs or hide validation errors."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QScrollArea

from struct_ai.gui.widgets.section_form import SectionForm
from struct_ai.services import engine_service as service


def make_form(qtbot, tool):
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    form = SectionForm(tool)
    scroll.setWidget(form)
    scroll.resize(640, 600)
    qtbot.addWidget(scroll)
    scroll.show()
    return form, scroll  # Keep the top-level Qt owner alive; qtbot stores a weak reference.


@pytest.mark.parametrize("tool", [t.id for t in service.list_section_tools()])
def test_guided_navigation_keeps_all_values_blank_and_emits_no_edit(qtbot, tool):
    form, _scroll = make_form(qtbot, tool)
    before, edits = form.values(), []
    form.edited.connect(edits.append)
    assert set(before.values()) == {""}
    assert form.all_inputs.isChecked()
    assert not form.step_selector.isVisible()
    assert not form.previous_step.isVisible() and not form.next_step.isVisible()
    for _title, group, ancestors in form._groups:
        applicable = all(form.fields[path].currentData() == "value" for path in ancestors)
        assert group.isVisible() is applicable
        if applicable:
            assert group.isEnabled()
    qtbot.mouseClick(form.all_inputs, Qt.MouseButton.LeftButton)
    assert not form.all_inputs.isChecked() and form.step_selector.isVisible()
    for i in range(form.step_selector.count()):
        form.step_selector.setCurrentIndex(i)
        assert form.values() == before
    qtbot.mouseClick(form.all_inputs, Qt.MouseButton.LeftButton)
    assert form.all_inputs.isChecked() and not form.step_selector.isVisible()
    assert form.values() == before and not edits


def test_footing_is_four_short_groups_and_error_reveals_soil_input(qtbot):
    form, _scroll = make_form(qtbot, "square_footing")
    assert form.step_selector.count() == 4
    form.all_inputs.setChecked(False)
    capacity = form.fields["soil.allowable_bearing_pressure_kpa"]
    assert not capacity.isVisible()
    before = form.values()
    form.highlight_error({"limit": [{"loc": ["soil", "allowable_bearing_pressure_kpa"]}]})
    qtbot.waitUntil(capacity.isVisible)
    assert capacity.property("invalid")
    assert form.values() == before
    assert "Soil" in form.step_selector.currentText()
    qtbot.mouseClick(form.next_step, Qt.MouseButton.LeftButton)
    assert form.fields["provision.thickness_mm"].isVisible()
    assert not capacity.isVisible()
    qtbot.mouseClick(form.previous_step, Qt.MouseButton.LeftButton)
    assert capacity.isVisible()


def test_null_and_conditional_input_semantics_survive_both_presentation_modes(qtbot):
    form, _scroll = make_form(qtbot, "column_interaction")
    fields = service.load_section_sample("column_interaction", "SAMPLE_column_biaxial")
    form.set_fields(fields)
    form.show_field("cage.arrangement")
    alternate = form.fields["cage.alternate_bar_diameter_mm"]
    assert not alternate.isVisible()
    combo = form.fields["cage.arrangement"]
    combo.setCurrentIndex(combo.findData("SYMMETRIC_ALTERNATING_PERIMETER"))
    assert alternate.isVisible()
    alternate.setText("22")
    before = form.values()
    for checked in (True, False, True, False):
        form.all_inputs.setChecked(checked)
        assert alternate.isVisible() and form.values() == before
    combo.setCurrentIndex(combo.findData("SYMMETRIC_RECTANGULAR_PERIMETER"))
    assert not alternate.isVisible() and alternate.text() == "22"


def test_development_surface_is_an_explicit_required_manual_choice(qtbot):
    form, _scroll = make_form(qtbot, "development_length")
    surface = form.fields["bar_surface_condition"]
    assert surface.currentData() == ""
    assert surface.findData("UNCOATED") >= 0
    for condition in ("COATED", "OTHER", "UNKNOWN"):
        index = surface.findData(condition)
        assert index >= 0
        assert "BLOCKED" in surface.itemText(index)
    uncoated = surface.findData("UNCOATED")
    assert "manually confirm" in surface.itemText(uncoated)
    assert "manually confirm UNCOATED" in surface.toolTip()
    fields = service.load_section_sample("development_length", "SAMPLE_beam_development_length")
    form.set_fields(fields)
    assert form.values()["bar_surface_condition"] == "UNCOATED"


def test_nested_groups_reveal_error_and_optional_sections_do_not_invent_presence(qtbot):
    form, _scroll = make_form(qtbot, "shear_torsion")
    fields = service.load_section_sample("shear_torsion", "SAMPLE_beam_shear")
    form.set_fields(fields)
    before = form.values()
    form.highlight_error({"value": {"field": "flexure.geometry.web_width_mm"}})
    assert form.fields["flexure.geometry.web_width_mm"].isVisible()
    assert form.values() == before
    form.show_field("torsion_geometry?presence")
    assert form.fields["torsion_geometry?presence"].currentData() == "null"
    assert not form.fields["torsion_geometry.corner_bar_width_mm"].isVisible()
    form.all_inputs.setChecked(True)
    assert not form.fields["torsion_geometry.corner_bar_width_mm"].isVisible()
    assert form.values() == before
