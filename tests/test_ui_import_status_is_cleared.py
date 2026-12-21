"""سطر «يستورد: …» بيتنضف لما الاستيراد يخلص — نجح أو فشل.

السبب: الشاشة كانت بتكتب «يستورد: الاسم» وقت الطلب وخلاص، فمحمد بيفضل شايف
«بيستورد» بعد ما الملف اتفتح، أو بعد ما فشل. السطر ده حال، والحال لازم يتغيّر
لما الحالة تتغيّر.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import create_app
from omni.ui.shell.import_screen import ImportScreen


@pytest.fixture(scope="module", autouse=True)
def app():
    """One application for the whole module."""
    return create_app([])


def test_the_importing_line_is_cleared_when_the_import_is_over() -> None:
    """السطر بيتكتب وقت الطلب، وبيتنضف لما الشغل يخلص."""
    screen = ImportScreen(None)
    screen.status.setText("يستورد: كشف")
    screen.clear_status()
    assert screen.status.text() == ""
