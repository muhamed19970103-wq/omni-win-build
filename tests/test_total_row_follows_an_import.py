"""سطر الإجمالي بيتبع أعمدة الملف اللي اتفتح، مش أعمدة أول جدول.

العيب اللي التستات دي بتحرسه: `TotalRow` بيبني خانة لكل عمود **وقت البناء**،
و`rebuild_total_row()` كانت بتتنادى من `show_table` بس. البرنامج بيفتح بمشروع
نموذجي، وبعد استيراد ملف ١٢ عمود كان سطر الإجمالي بيفضل بخانات الأعمدة القديمة:
أرقام صح تحت أعمدة مش بتاعتها، وأعمدة مالهاش إجمالي خالص. ده أخطر من خانة
فاضية، فالتست بيقارن كل خانة بمجموع عمودها هي، مش بعدد الخانات بس.

كل عمود بيتقارن باسمه (`column_label`) مش برقمه، عشان عمود رقم الصف بيتحسب
معاهم وموضعه مش جزء من اللي بنختبره.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import openpyxl
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel

ROWS = 10
#: العمود الرقمي (باسمه في الملف) وقيمته في كل صف. الأرقام مختلفة عشان أي
#: إزاحة بين الخانة والعمود تبان فورًا.
NUMERIC = {"c2": 6, "c6": 14, "c10": 25}
EXPECTED = {name: value * ROWS for name, value in NUMERIC.items()}


@pytest.fixture(scope="module")
def app():
    """One application for the whole module."""
    return create_app([])


def _window(app: object) -> object:
    """A window on a six-column project, the way the program opens."""
    frame = pd.DataFrame(
        {f"عمود {index}": [f"قيمة {index}" for _ in range(3)] for index in range(6)}
    )
    connection = duckdb.connect()
    connection.register("src", frame)
    window = main_window(DuckTableModel(connection, "src"), dataset_label="مشروع", frame=frame)
    window.show()
    app.processEvents()
    return window


def _workbook(path: Path, columns: int) -> Path:
    """A workbook with `columns` columns; the ones in NUMERIC carry known sums."""
    workbook = openpyxl.Workbook(write_only=True)
    sheet = workbook.create_sheet("data")
    sheet.append([f"c{index}" for index in range(columns)])
    for row in range(ROWS):
        sheet.append([NUMERIC.get(f"c{index}", f"نص {row}-{index}") for index in range(columns)])
    workbook.save(path)
    return path


def _cells(window: object) -> dict[int, str]:
    """The text of every total-row cell, by model column."""
    row = window.grid.total_row
    return {
        column: row.label(column).text().replace("\u200e", "").strip() for column in row._labels
    }


def test_the_total_row_has_a_cell_under_every_column_of_the_imported_file(
    app, tmp_path: Path
) -> None:
    """Import 12 columns over a 6-column project: one cell per column, each under its own."""
    window = _window(app)
    before = window.grid._table_model.columnCount()
    assert before == 7, (
        f"the sample project should open with 6 columns and the row number, got {before}"
    )

    window.shell.load_path(_workbook(tmp_path / "اثنا-عشر.xlsx", 12))
    window.shell.wait_for_load()
    QApplication.instance().processEvents()

    model = window.grid._table_model
    assert model.columnCount() == 13, f"the import put {model.columnCount()} columns on screen"
    cells = _cells(window)
    assert len(cells) == 13, f"the total row has {len(cells)} cells for 12 columns: {cells}"

    for column in range(model.columnCount()):
        if model.is_row_number(column):
            assert cells[column] == "الإجمالي"
            continue
        name = model.column_label(column)
        expected = EXPECTED.get(name)
        if expected is None:
            assert cells[column] == "", (
                f"column {name} is not numeric but its total says {cells[column]!r}"
            )
        else:
            assert cells[column] == f"{expected}", (
                f"column {name} adds up to {expected}, the total row says {cells[column]!r}"
            )
    window.close()


def test_a_file_with_fewer_columns_leaves_no_cell_past_the_last_one(app, tmp_path: Path) -> None:
    """Import 5 columns over a 6-column project: nothing after the last column."""
    window = _window(app)
    window.shell.load_path(_workbook(tmp_path / "خمسة.xlsx", 5))
    window.shell.wait_for_load()
    QApplication.instance().processEvents()

    model = window.grid._table_model
    assert model.columnCount() == 6, (
        f"5 data columns + the row number should be 6, got {model.columnCount()}"
    )
    cells = _cells(window)
    assert len(cells) == 6, f"the total row kept {len(cells)} cells for 5 columns: {cells}"
    assert 6 not in cells, f"a cell past the last column: {cells}"
    assert 7 not in cells, f"a cell past the last column: {cells}"
    for column in range(model.columnCount()):
        if model.is_row_number(column):
            continue
        name = model.column_label(column)
        expected = EXPECTED.get(name)
        assert cells[column] == ("" if expected is None else f"{expected}"), (
            f"column {name} says {cells[column]!r}"
        )
    window.close()
