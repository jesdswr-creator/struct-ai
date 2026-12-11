"""Detect unavailable native Qt shared libraries without hiding GUI acceptance gates."""

from __future__ import annotations

import importlib


def qt_import_error() -> str | None:
    """Return the actual import failure for QtGui or None when its native runtime loads."""
    try:
        importlib.import_module("PySide6.QtGui")
    except (ImportError, OSError) as error:
        return f"{type(error).__name__}: {error}"
    return None


def skip_module_without_qt() -> None:
    """Skip only modules whose tests require Qt, preserving the reason in pytest output."""
    import pytest

    error = qt_import_error()
    if error is not None:
        pytest.skip(f"Native Qt runtime unavailable: {error}", allow_module_level=True)
