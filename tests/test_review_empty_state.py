"""الطابور الفاضي في شاشة المراجعة: بلوك بيقول منين البنود بتيجي، مش جدول فاضي.

العيب اللي الاختبار ده بيحرسه: الشاشة كانت بتعرض رأس جدول وبعده فراغ كبير،
وفيه سطر صغير «لا صفوف لعرضها» في النص. القارئ ما كانش يعرف هل الشاشة بايظة،
ولا مستنية منه حاجة، ولا منين البنود بتوصل أصلًا.

الضابط السالب: بنود موجودة = الجدول وأدوات القرار ظاهرين والبلوك مخفي،
فالحالتين ما يقدروش يظهروا مع بعض.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from omni.ui.shell.review_screen import ReviewScreen


@pytest.fixture(scope="module", autouse=True)
def app():
    """One application for the whole file."""
    return QApplication.instance() or QApplication([])


@pytest.fixture
def screen():
    return ReviewScreen()


def test_an_empty_queue_shows_the_explanation_instead_of_a_bare_table(screen) -> None:
    assert screen.queue() == []
    assert screen._empty.isVisible() is False or screen._empty.isVisibleTo(screen)
    assert screen._empty.isHidden() is False, "the empty block is hidden with an empty queue"
    assert screen._table.isHidden() is True, "an empty queue must not leave a bare table"
    assert screen._filter.isHidden() is True, "a reason filter with no reasons is a dead control"
    assert screen._reason.isHidden() is True
    assert screen._buttons_row_widget.isHidden() is True


def test_the_empty_block_offers_a_real_way_to_the_assurance_screen(screen) -> None:
    seen: list[bool] = []
    screen.open_assurance.connect(lambda: seen.append(True))
    assert screen._empty_action.text().strip() != ""
    screen._empty_action.click()
    assert seen == [True], "the button on the empty block must open the assurance screen"


def test_the_negative_control_a_queue_shows_the_table_and_hides_the_block(screen) -> None:
    """الضابط السالب: جدول فيه صفوف → الجدول ظاهر والبلوك مخفي."""
    import duckdb  # noqa: PLC0415 - استيراد وقت الحاجة

    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة

    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE t AS SELECT '2026-01-05' AS d, 1000.0 AS amount FROM range(12) "
        "UNION ALL SELECT '2026-02-09', 1000000.0"
    )
    screen.set_model(DuckTableModel(connection, "t"))
    assert screen.queue(), "the outlier row must reach the queue, or the control proves nothing"
    assert screen._empty.isHidden() is True
    assert screen._table.isHidden() is False
    assert screen._buttons_row_widget.isHidden() is False
