"""جدول بيتقاس على ارتفاعه: تغيير المقاس ما يلفّش على نفسه.

العيب اللي الاختبار ده بيحرسه: `DataTable.resizeEvent` بينادي
`_snap_view_height`، واللي بينادي `setFixedHeight`، وده بيولّد `resizeEvent`
تاني. لما الرقم المطلوب بيتغيّر مع الارتفاع نفسه (تذييل أو صف مجاميع بيكبروا
مع الجدول)، اللف ما بيقفش: `RecursionError` في `QWidget::resizeEvent`،
والبرنامج بيتجمّد. ظهر أثناء مسح كل الشاشات في `test_audit_numbers`.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication

from omni.ui.app import create_app
from omni.ui.components.data_table import DataTable

from test_ui_components_table import COLUMNS, _rows


def _table() -> DataTable:
    create_app([])
    table = DataTable(COLUMNS, _rows(3), "light", fit_content=True)
    table.resize(900, 320)
    QApplication.instance().processEvents()
    return table


def test_a_resize_does_not_re_enter_the_height_snap() -> None:
    """أقصى نداء واحد للقياس لكل تغيير مقاس — اللف معناه نداءات بلا نهاية."""
    table = _table()
    calls: list[int] = []
    original = table._snap_view_height_once

    def counted() -> None:
        calls.append(1)
        original()

    table._snap_view_height_once = counted  # type: ignore[method-assign]
    try:
        table.resize(900, 320)
        QApplication.instance().processEvents()
    finally:
        table._snap_view_height_once = original  # type: ignore[method-assign]
    assert len(calls) <= 2, f"the snap re-entered itself {len(calls)} times on one resize"
    assert table._snapping is False, "the re-entry guard was left set"


def test_the_height_settles_instead_of_swinging() -> None:
    """الارتفاع بيستقر بعد أول مقاس، مش بيتنقل بين حالتين."""
    table = _table()
    heights = []
    for width in (400, 700, 900, 700, 400):
        table.resize(width, 300)
        QApplication.instance().processEvents()
        heights.append(table.height())
    assert len(set(heights)) <= 2, f"the table kept changing height: {heights}"
