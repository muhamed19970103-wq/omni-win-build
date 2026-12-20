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


MEEZAN = Path(__file__).parent / "corpus" / "docx-fixtures" / "meezan-4col-nested.docx"


def test_the_document_export_uses_the_pdf_writer_and_names(tmp_path) -> None:
    """مسار واحد للتصدير: نفس كاتب PDF، وأسماء `DOC_جدول_N` لكل جدول وعمود رقمي."""
    from omni.export.pdf_workbook import docx_to_excel  # noqa: PLC0415

    target = tmp_path / "meezan.xlsx"
    result = docx_to_excel(MEEZAN, target)
    assert target.exists()
    assert result.sheets == 4  # الفهرس + ٣ جداول
    names = set(result.column_names)
    assert "DOC_جدول_1_مدين" in names
    assert "DOC_جدول_1_الرصيد" in names


def test_numbers_land_as_numbers_and_text_stays_text(tmp_path) -> None:
    import openpyxl  # noqa: PLC0415

    from omni.export.pdf_workbook import docx_to_excel  # noqa: PLC0415

    target = tmp_path / "meezan.xlsx"
    docx_to_excel(MEEZAN, target)
    sheet = openpyxl.load_workbook(target)["جدول 1"]
    assert sheet.cell(row=2, column=1).value == "النقدية بالصندوق"
    assert sheet.cell(row=2, column=2).value == 125000
    assert sheet.cell(row=3, column=4).value == -10032.4


def test_the_export_refuses_to_write_over_formulas(tmp_path) -> None:
    """نفس حوار تعارض الصيغ بتاع PDF — مش نسخة تانية."""
    import openpyxl  # noqa: PLC0415

    from omni.export.pdf_workbook import ExportError, docx_to_excel  # noqa: PLC0415

    target = tmp_path / "book.xlsx"
    book = openpyxl.Workbook()
    book.active.title = "ملخص"
    book.active["A1"] = "=SUM(1,2)"
    book.save(target)
    with pytest.raises(ExportError) as refusal:
        docx_to_excel(MEEZAN, target, sheet="ملخص", cell="A1")
    assert refusal.value.code == "OMNI-EXP-034"


def test_a_table_inside_a_cell_is_still_text_not_a_table() -> None:
    """DF-274 مثبَّت: الجدول الابن بييجي نص في خلية واحدة، مش جدول مستقل.

    البند مفتوح في `docs/OPEN-DEFECTS.md`؛ التست ده بيحرس الحالة الحالية عشان
    ما تتغيّرش بالسكوت، وأول ما الجدول الابن يبقى جدول بيتغيّر مع البند.
    """
    outline = _read_docx_inline(MEEZAN)
    assert len(outline.tables) == 3
    nested = outline.tables[2]
    assert nested.cells[1][1] == "أب12"
