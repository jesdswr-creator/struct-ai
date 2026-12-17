"""Repeated bootstrap preserves Fusion without needlessly restyling all live widgets."""

from PySide6.QtWidgets import QProxyStyle

from struct_ai.gui.app import configure_application


def test_application_configuration_reuses_existing_fusion_style(qapp):
    qapp.setStyle("Fusion")
    existing = qapp.style()
    configure_application(qapp)
    assert qapp.style() is existing
    assert qapp.style().objectName().casefold() == "fusion"
    assert qapp.applicationName() == "struct_ai"
    assert qapp.organizationName() == "struct_ai"
    assert qapp.font().pixelSize() == 14
    assert "Inter" in qapp.font().families()


def test_application_configuration_replaces_a_different_style(qapp):
    alternate = QProxyStyle("Fusion")
    alternate.setObjectName("non-fusion-style")
    qapp.setStyle(alternate)
    assert qapp.style().objectName() == "non-fusion-style"
    configure_application(qapp)
    assert qapp.style().objectName().casefold() == "fusion"
