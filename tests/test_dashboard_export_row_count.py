"""اللوحة المصدَّرة بتقول كام صف من كام (DF-129).

الملف كان فيه أول 100 صف والجدول عنوانه «الصفوف اللي الأرقام دي طالعة منها»،
فالقارئ بيفتكر إنه شاف كل البيانات. دلوقتي العنوان بيقول «100/150».
"""

from __future__ import annotations

import os

import duckdb
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel
from omni.ui.shell.dashboard_export import export_html


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


@pytest.fixture
def window():
    """جدول 150 صف — أكبر من حد المية."""
    con = duckdb.connect()
    con.execute("CREATE TABLE src AS SELECT i AS رقم, i * 2.5 AS مبلغ FROM range(150) t(i)")
    win = main_window(DuckTableModel(con, "src"), dataset_label="اختبار", with_shell=True)
    yield win
    win.close()


def test_the_export_says_how_many_rows_it_carries(window, tmp_path) -> None:
    """الملف فيه 100 صف، والعنوان بيقول 100 من 150."""
    written = export_html(window.shell.dashboard, tmp_path / "لوحة.html")
    text = written.read_text(encoding="utf-8")
    assert "100/150" in text, text[:400]


def test_the_export_of_a_short_table_has_no_fraction(tmp_path) -> None:
    """جدول أقصر من الحد: مفيش كسر في العنوان — كل الصفوف موجودة."""
    con = duckdb.connect()
    con.execute("CREATE TABLE small AS SELECT i AS رقم FROM range(3) t(i)")
    win = main_window(DuckTableModel(con, "small"), dataset_label="صغير", with_shell=True)
    try:
        written = export_html(win.shell.dashboard, tmp_path / "صغير.html")
        text = written.read_text(encoding="utf-8")
        assert "/3" not in text
    finally:
        win.close()
