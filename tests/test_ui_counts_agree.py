"""A file has one column count: the chips above and the status bar below agree."""

from __future__ import annotations

import os
import re

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni import desktop
from omni.branding.counts import count_of
from omni.ui.widgets.chrome import ProjectBar


@pytest.fixture(scope="module")
def window():
    """One real window on a sample project."""
    app, built, facts = desktop.build_window(["--check"])
    built.shell._after_load(facts)
    built.show()
    for _ in range(3):
        app.processEvents()
    yield built, facts
    built.close()


def _first_number(text: str) -> int:
    match = re.search(r"[\d,]+", text)
    assert match is not None, text
    return int(match.group(0).replace(",", ""))


def test_the_project_bar_and_the_status_bar_count_the_same_columns(window) -> None:
    built, _facts = window
    bar = built.findChild(ProjectBar)
    assert bar is not None
    chips = [chip.text() for chip in bar.chips]
    status = built.status_text()
    # عدد الأعمدة اللي في الشريط هو اللي الجدول بيقوله، والاختبار بيقارن الصيغة
    # اللي وحدة الجمع بتطلعها لنفس الرقم — «5 أعمدة» للعدد ٥، و«36 عمودًا» لـ٣٦.
    status_columns = _first_number(status.split("•")[-1])
    expected = count_of(status_columns, "shell.project.columns", latin=True)
    assert expected in status, status
    column_chip = next(text for text in chips if text == expected)
    assert _first_number(column_chip) == status_columns


def test_the_row_number_gutter_is_not_counted_as_a_column(window) -> None:
    """عمود الترقيم «#» بيرسمه الجدول، مش عمود في الملف."""
    built, _facts = window
    _rows, columns = built.dataset_counts()
    assert columns == len(built._model.columns)
    assert built._model.columnCount() > columns  # الترقيم موجود في العرض بس
