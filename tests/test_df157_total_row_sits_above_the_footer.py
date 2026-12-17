"""DF-157: صف الإجمالي بيقعد تحت الشبكة وفوق التذييل، ومش متراكب على أي منهم.

القياس اللي سجّل العيب: شاشة التحليل على ملف ٣٦ صفًا في نافذة ١٤٤٠×٩٠٠ — الإجمالي
«2,545,485.54» كان مترسوم **فوق** سطر التذييل «عرض ١ إلى ١٢ من ٣٦ صفًا»، والاتنين
مش مقروئين. التست ده بيقيس الهندسة نفسها: ترتيب الأشرطة الثلاثة ومنع التقاطع.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import duckdb
from PySide6.QtWidgets import QApplication

from omni.ui.app import create_app
from omni.ui.shell.analysis import AnalysisScreen

TOTAL = {"amount": "2,545,485.54"}


@pytest.fixture(scope="module", autouse=True)
def app():
    """One application for the whole module."""
    return create_app([])


def _screen(rows: int) -> AnalysisScreen:
    """شاشة التحليل على جدول حقيقي: ٣٦ صفًا (أكتر من صفحة) أو ٣ صفوف."""
    connection = duckdb.connect()
    # العدد جاي من التست نفسه (36 أو 3)، مش من أي إدخال خارجي.
    connection.execute(
        "CREATE TABLE src AS SELECT i AS amount, i * 2 AS qty FROM range(?) t(i)",
        [rows],
    )
    screen = AnalysisScreen(None, "light")
    screen.set_source(connection, "src")
    screen.resize(1440, 900)
    screen.show()
    for _ in range(4):
        QApplication.instance().processEvents()
    return screen


@pytest.mark.parametrize("rows", [36, 3])
def test_the_total_row_sits_between_the_grid_and_the_footer(rows: int) -> None:
    screen = _screen(rows)
    table = screen._table
    table.set_total(TOTAL)
    for _ in range(4):
        QApplication.instance().processEvents()
    view = table.view.geometry()
    total = table.total.geometry()
    footer = table.footer.geometry()
    assert table.total.isVisible(), "صف الإجمالي مش ظاهر أصلًا"
    assert not total.intersects(footer), f"الإجمالي فوق التذييل: {total} × {footer}"
    assert not total.intersects(view), f"الإجمالي فوق الشبكة: {total} × {view}"
    assert view.bottom() < total.top(), f"الشبكة مش فوق الإجمالي: {view} × {total}"
    assert total.bottom() < footer.top(), f"الإجمالي مش فوق التذييل: {total} × {footer}"
    screen.close()


def test_the_guard_notices_a_total_row_that_overlaps_the_footer() -> None:
    """تجربة عكسية: لو الإجمالي اتحرك على التذييل، نفس الشروط بتفشل.

    من غيرها التست بيثبت إن الشاشة سليمة، مش إنه بيمسك العيب اللي اتسجّل.
    """
    screen = _screen(3)
    table = screen._table
    table.set_total(TOTAL)
    for _ in range(4):
        QApplication.instance().processEvents()
    table.total.setGeometry(table.footer.geometry())
    total = table.total.geometry()
    footer = table.footer.geometry()
    assert total.intersects(footer), "المقاس اللي في العيب مش بيتمسك بالتقاطع"
    assert not total.bottom() < footer.top()
    screen.close()
