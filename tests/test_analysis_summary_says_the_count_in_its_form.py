"""سطر حصيلة شاشة التحليل بيكتب العدد بصيغته الصح (DF-190).

«3 صفًا» بتنوين النصب غلط: 3-10 جمع («3 صفوف»)، و2 مثنى («صفّان»)، و11-99
مفرد منصوب («11 صفًا»). السطر كان بيلزق صيغة واحدة على كل عدد.
"""

from __future__ import annotations

import os

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel


@pytest.fixture(scope="module", autouse=True)
def app():
    return create_app([])


def _summary(rows: int, columns: int) -> str:
    """سطر الحصيلة من الشاشة نفسها، على جدول بعدد صفوف وأعمدة معروف."""
    data = {f"عمود {index}": [float(row) for row in range(rows)] for index in range(columns)}
    frame = pd.DataFrame(data)
    connection = duckdb.connect()
    connection.register("src", frame)
    win = main_window(DuckTableModel(connection, "src"), dataset_label="اختبار", with_shell=True)
    try:
        # الشاشة بتقرا الجدول المفتوح لما التحميل بيخلص، مش عند البناء.
        win.shell._after_load({"dataset": "اختبار", "rows": rows})
        return win.shell.analysis.summary()
    finally:
        win.close()


def test_three_rows_read_as_three_rows_not_three_accusatives() -> None:
    assert _summary(3, 2).startswith("3 صفوف"), _summary(3, 2)


def test_two_columns_read_as_a_dual() -> None:
    assert "عمودين" in _summary(3, 2), _summary(3, 2)


def test_eleven_rows_take_the_accusative_singular() -> None:
    assert _summary(11, 1).startswith("11 صفًا"), _summary(11, 1)


def test_one_row_is_a_singular_not_a_number() -> None:
    assert _summary(1, 1).startswith("صف واحد"), _summary(1, 1)
