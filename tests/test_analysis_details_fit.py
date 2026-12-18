"""لوحة «تعريف الأعمدة» في التحليل: كل الأعمدة ظاهرة، مفيش تمرير جوه كارت مقصوص.

العيب اللي الاختبار ده بيحرسه: اللوحة كان ليها حد أقصى ثابت للارتفاع، فجدول
التعريف كان بيتقصّ عند الصف الرابع تقريبًا وآخر الأعمدة كانت بتختفي ورا شريط
تمرير جوه الكارت. القارئ كان بيشوف تعريف نص الأعمدة وبس.

الضابط السالب: عمود زيادة = اللوحة أعلى، فالارتفاع بيتبع المحتوى مش رقم ثابت.
"""

from __future__ import annotations

import duckdb
import pytest

pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication


def _pump(rounds: int = 15) -> None:
    """لف دورة أحداث، لأن الأبعاد بتتحسب في أحداث العرض مش عند البناء."""
    for _ in range(rounds):
        QApplication.processEvents()


def _window(columns: int) -> object:
    """نافذة فيها جدول بعدد أعمدة معروف، والتحليل مفتوح عليه."""
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    # الأسماء من عدّاد داخلي، مش من أي نص خارجي: مفيش حقن هنا.
    names = ", ".join(f"range * {index + 1} AS c{index}" for index in range(columns))
    connection = duckdb.connect()
    connection.execute(f"CREATE TABLE t AS SELECT {names} FROM range(6)")  # noqa: S608
    create_app([])
    window = MainWindow(DuckTableModel(connection, "t"), dataset_label="demo", with_shell=True)
    # الأبعاد بتتحسب في أحداث العرض، فالنافذة لازم تتعرض وتلف دورة أحداث قبل القياس.
    window.resize(1356, 1150)
    window.show()
    # التاب لازم يبقى هو المعروض، وإلا الشاشة ما بتتقاسش أصلاً.
    window.tabs.setCurrentWidget(window.shell.analysis)
    for _ in range(15):
        QApplication.processEvents()
    return window


def test_every_column_has_its_row_visible_without_an_inner_scrollbar() -> None:
    """ستة أعمدة: اللوحة بتعرض ستة صفوف، ومفيش تمرير جوه الشبكة."""
    window = _window(6)
    window.shell._point_screens_at_model()
    _pump()
    screen = window.shell.analysis
    profile = screen._profile
    rows = len(profile.model.rows)
    assert rows >= 1, "the profile table is empty, so the check proves nothing"
    view = profile.view
    row_h = view.verticalHeader().defaultSectionSize()
    needed = view.horizontalHeader().height() + rows * row_h
    assert view.height() >= needed, f"view {view.height()} < content {needed}"
    assert view.verticalScrollBar().maximum() == 0, "the profile rows scroll inside a clipped card"


def test_the_negative_control_more_columns_make_the_panel_taller() -> None:
    """الضابط السالب: عمود زيادة = لوحة أعلى، فالرقم مش ثابت في الكود."""
    short = _window(3)
    short.shell._point_screens_at_model()
    _pump()
    short_height = short.shell.analysis._details.height()
    tall = _window(9)
    tall.shell._point_screens_at_model()
    _pump()
    tall_height = tall.shell.analysis._details.height()
    assert tall_height > short_height, (short_height, tall_height)
