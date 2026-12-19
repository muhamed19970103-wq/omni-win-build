"""تبديل الأعمدة على شاشة «التحليل» — الصف القديم مايترسمش تحت الأعمدة الجديدة.

البج اللي اتكسر عليه الاستيراد التاني: الجدول كان بيعيد الرسم جوّه `set_columns`
بصفوف الملف القديم (٦ قيم) وأعمدة الملف الجديد (١٠)، فيرمي
`ValueError: a row of 6 values for 10 columns` وده كان بيوقف `_after_load`.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import polars as pl

from omni.ui.app import create_app
from omni.ui.shell.analysis import AnalysisScreen


@pytest.fixture(scope="module", autouse=True)
def app():
    """One application for the whole module."""
    return create_app([])


@pytest.fixture(scope="module")
def screen() -> AnalysisScreen:
    """شاشة تحليل واحدة على مستوى الملف: بناء الشاشة مش رخيص."""
    return AnalysisScreen(theme_name="light")


def test_a_second_file_with_more_columns_does_not_break_the_table(screen: AnalysisScreen) -> None:
    """الملف الأول ٥ أعمدة والتاني ٩: الشاشة بتتحدّث من غير استثناء."""
    first = pl.DataFrame(
        {
            "رقم القيد": [1, 2],
            "الحساب": ["صندوق", "بنك"],
            "مدين": [100.0, 200.0],
            "دائن": [0.0, 50.0],
            "الرصيد": [100.0, 150.0],
        }
    )
    second = pl.DataFrame(
        {
            "القطر": ["12 مم", "16 مم"],
            "السماكة": ["2 مم", "3 مم"],
            "الطول": ["1000 مم", "2000 مم"],
            "الوزن": ["5 كجم", "7 كجم"],
            "المادة": ["حديد", "نحاس"],
            "القطر (رقم)": [12.0, 16.0],
            "السماكة (رقم)": [2.0, 3.0],
            "الطول (رقم)": [1000.0, 2000.0],
            "الوزن (رقم)": [5.0, 7.0],
        }
    )
    screen.set_frame(first)
    assert screen._data_columns == list(first.columns)

    screen.set_frame(second)
    assert screen._data_columns == list(second.columns)
    table = screen._table
    assert table.row_count == 2
    # + عمود رقم الصف اللي شاشة التحليل بتحطه أول عمود
    assert table.model.columnCount() == len(second.columns) + 1
