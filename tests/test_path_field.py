import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QLineEdit

from app.ui.path_field import (
    UNSET_TEXT,
    effective_value,
    set_effective_placeholder,
    set_effective_tooltip,
)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    return app


def test_effective_value_uses_text():
    assert effective_value("/a/b", "/default") == "/a/b"


def test_effective_value_falls_back_to_default():
    assert effective_value("  ", "/default") == "/default"


def test_effective_value_empty_without_default():
    assert effective_value("", None) == ""


def test_effective_value_whitespace_without_default():
    assert effective_value("   ", None) == ""


def test_tooltip_whitespace_unset(qapp):
    edit = QLineEdit()
    set_effective_tooltip(edit, "   ", None)
    assert edit.toolTip() == UNSET_TEXT


def test_placeholder_shows_default(qapp):
    edit = QLineEdit()
    set_effective_placeholder(edit, "/tmp/cs.json")
    assert edit.placeholderText() == "預設: /tmp/cs.json"


def test_placeholder_unset(qapp):
    edit = QLineEdit()
    set_effective_placeholder(edit, None)
    assert edit.placeholderText() == UNSET_TEXT


def test_tooltip_uses_value(qapp):
    edit = QLineEdit()
    set_effective_tooltip(edit, "/custom", "/default")
    assert edit.toolTip() == "/custom"


def test_tooltip_falls_back_to_default(qapp):
    edit = QLineEdit()
    set_effective_tooltip(edit, "", "/default")
    assert edit.toolTip() == "/default"


def test_tooltip_unset(qapp):
    edit = QLineEdit()
    set_effective_tooltip(edit, "", None)
    assert edit.toolTip() == UNSET_TEXT
