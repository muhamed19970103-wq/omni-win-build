"""جداول الوورد: بتتعرض كجداول، والدمج ما يبوّظش الشبكة، والتاب بيفتح بالمعاينة.

العيب اللي الحارس ده بيقفله (محمد، ١٩ ديسمبر): «وورد الفقرات شغالة والجداول
مش بتتعرض». التاب كان موجود بس بيتعمر بعد التحميل بس، وخلية `gridSpan` كانت
بتقصّر الصف فيطلع الجدول بأعمدة ناقصة.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.readers.ooxml import _read_docx_inline
from omni.ui.shell.document_tables import tables_of

FIXTURE = Path(__file__).parent / "corpus" / "docx-fixtures" / "tables-arabic-merged.docx"


def test_every_table_in_the_document_comes_out_with_its_own_grid() -> None:
    outline = _read_docx_inline(FIXTURE)
    assert len(outline.tables) == 2
    first, second = outline.tables
    assert (first.rows, first.columns) == (3, 3)
    assert first.cells[1] == ("النقدية بالصندوق", "125,000.00", "0.00")
    assert second.cells[1] == ("إجمالي الإيرادات", "مبيعات", "300,000.00")


def test_a_merged_cell_keeps_the_row_width() -> None:
    """`gridSpan` بياخد عمودين: الصف بيفضل ٣ أعمدة، والخلية المدمجة فاضية."""
    second = _read_docx_inline(FIXTURE).tables[1]
    assert {len(row) for row in second.cells} == {3}
    assert second.cells[0] == ("البند", "", "المبلغ")
    assert second.cells[2] == ("مصروفات", "120,000.00", "")


def test_the_panel_titles_each_table_with_its_size() -> None:
    titles = [title for title, _rows in tables_of(_read_docx_inline(FIXTURE))]
    assert len(titles) == 2
    assert all("3" in title for title in titles)
