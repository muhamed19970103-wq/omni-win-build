"""جدول اللوحة المصدَّر بيتنسّق زي الشاشة، مش كله فلوس (DF-136).

كل عمود عشري كان بيتنسّق بـ`number_text(value, "money")`، فعمود كمية 12.5
كان يطلع 12.50 في الملف، والشاشة بتعرضه 12.5. القاعدة اللي بتقرر «فلوس ولا
لأ» بتقرا اسم العمود، مش نوعه.
"""

from __future__ import annotations

import os
import re

import duckdb
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel, display_value
from omni.ui.shell.dashboard_export import export_html


@pytest.fixture(scope="module", autouse=True)
def app():
    return create_app([])


def test_a_quantity_column_is_not_printed_as_money(tmp_path) -> None:
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE src AS SELECT 12.5 AS الكمية, 1500.0 AS المبلغ, "
        "15.5 AS المعدل FROM range(3) t(i)"
    )
    win = main_window(DuckTableModel(con, "src"), dataset_label="اختبار", with_shell=True)
    try:
        written = export_html(win.shell.dashboard, tmp_path / "لوحة.html")
        text = written.read_text(encoding="utf-8")
        cells = re.findall(r"<td>(.*?)</td>", text)
        # الشاشة بتنسّق 12.5 ككمية و1,500.00 كفلوس، والملف لازم يقول نفس الكلام
        assert display_value(12.5, "الكمية") in cells, cells[:8]
        assert display_value(1500.0, "المبلغ") in cells, cells[:8]
        assert "12.50" not in cells, "الكمية اتنسّقت كفلوس"
    finally:
        win.close()
