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


# ---------------------------------------------------------------------------
# عيوب الفريق (٢١ ديسمبر ٢٠٢٦): التصدير على مصنف موجود، والأسماء مع صف عنوان
# مدموج، ورسالة «لا يوجد جدول» جنب قايمة مليانة.
# ---------------------------------------------------------------------------


def _workbook_with_two_sheets_and_a_formula(path: Path) -> None:
    """مصنف محمد: «ملخص» فيها مجموع، و«البيانات» فيها الأرقام اللي بتتحسب."""
    import xlsxwriter  # noqa: PLC0415 - بناء ملف الشغل اللي التصدير هيعدّي عليه

    book = xlsxwriter.Workbook(str(path))
    summary = book.add_worksheet("ملخص")
    data = book.add_worksheet("البيانات")
    summary.write("A1", "إجمالي الحركة")
    summary.write_formula("B1", "=SUM(البيانات!B2:B10)", None, 55)
    data.write("A1", "البند")
    data.write("B1", "المبلغ")
    for row in range(2, 11):
        data.write(row - 1, 0, f"بند {row - 1}")
        data.write_number(row - 1, 1, row - 1)
    book.close()


def test_exporting_onto_an_existing_workbook_keeps_its_sheets_and_formulas(tmp_path) -> None:
    """العيب الحاجب (الفريق، ٢١ ديسمبر): التصدير على مصنف موجود كان بيمسح شيتاته.

    السيناريو اللي الفريق جرّبه: مصنف فيه «ملخص» فيها `=SUM(البيانات!B2:B10)`
    و«البيانات» فيها أرقام، وبعد تصدير جداول الوورد عليه النتيجة كانت
    `['الفهرس','جدول 1','جدول 2','جدول 3']` — الشيتين والصيغة اختفوا.

    الإصلاح في المنتج: `docx_to_excel` بيفتح المصنف الموجود ويضيف جواه أوراق
    جديدة؛ مفيش `Workbook()` فاضي بيكتب فوق الملف.
    """
    import openpyxl  # noqa: PLC0415 - فحص المصنف بعد التصدير

    from omni.export.pdf_workbook import docx_to_excel  # noqa: PLC0415

    target = tmp_path / "شغل-محمد.xlsx"
    _workbook_with_two_sheets_and_a_formula(target)
    before = openpyxl.load_workbook(target)
    assert before.sheetnames == ["ملخص", "البيانات"]

    result = docx_to_excel(MEEZAN, target)

    after = openpyxl.load_workbook(target)
    # ١) الشيتين لسه موجودين، والجداول اتضافت جنبهم.
    assert after.sheetnames[:2] == ["ملخص", "البيانات"]
    assert len(after.sheetnames) == 2 + 3
    assert result.rows > 0
    # ٢) الصيغة لسه صيغة، مش رقم متحسب ولا خلية فاضية.
    assert after["ملخص"]["B1"].value == "=SUM(البيانات!B2:B10)"
    assert after["البيانات"]["B2"].value == 1
    assert after["البيانات"]["B10"].value == 9


def test_the_old_replace_path_cannot_come_back(tmp_path, monkeypatch) -> None:
    """كونترول سالب: لو المسار القديم (مصنف جديد فوق الملف) رجع، التست ده يسقط.

    المسار القديم كان بينده `_new_workbook`، و`xlsxwriter` بيفتح الملف للكتابة
    من الأول فبيمسح اللي فيه. لو حد رجّع النداء ده، الاستدعاء هنا بيرمي.
    """
    import omni.export.pdf_workbook as writer  # noqa: PLC0415

    target = tmp_path / "موجود.xlsx"
    _workbook_with_two_sheets_and_a_formula(target)

    def _forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("المسار القديم رجع: مصنف جديد فوق ملف موجود")

    monkeypatch.setattr(writer, "_new_workbook", _forbidden)
    result = writer.docx_to_excel(MEEZAN, target)
    assert result.sheets == 5  # ٢ قديمين + ٣ جداول، ومفيش فهرس جديد


def _docx_with_a_merged_title_row(path: Path) -> None:
    """جدول عنوانه صف مدموج على كل الأعمدة، وتحته صف الأعمدة الحقيقي."""
    import docx  # noqa: PLC0415 - بناء المستند اللي الفريق وصفه

    document = docx.Document()
    table = document.add_table(rows=4, cols=3)
    title = table.cell(0, 0).merge(table.cell(0, 2))
    title.text = "ملخص الحركة"
    for column, value in enumerate(["البند", "المبلغ", ""]):
        table.cell(1, column).text = value
    for row, values in enumerate([["إيراد", "5000", "2"], ["مصروف", "3000", "4"]], start=2):
        for column, value in enumerate(values):
            table.cell(row, column).text = value
    document.save(path)


def test_a_merged_title_row_is_not_the_header_and_every_numeric_column_gets_a_name(
    tmp_path,
) -> None:
    """عيب خطير (الفريق، ٢١ ديسمبر): صف العنوان المدموج كان بيبلع أسماء الأعمدة.

    اللي اتشاف: `['DOC_جدول_1','DOC_جدول_2','DOC_جدول_2_عمود','DOC_جدول_3']` —
    ناقص `DOC_جدول_1_المبلغ`، فـ`=SUM()` على المبلغ مش شغالة. السبب إن أول صف
    (خلية واحدة مدموجة) كان بيتاخد كصف عناوين.

    الإصلاح: الصف المدموج عنوان جدول مش صف عناوين، وصف الأعمدة هو اللي بعده،
    والعمود اللي مالهوش عنوان بياخد اسمًا برقمه (`DOC_جدول_1_عمود_3`).
    """
    from omni.export.pdf_workbook import docx_to_excel  # noqa: PLC0415

    source = tmp_path / "عنوان-مدموج.docx"
    _docx_with_a_merged_title_row(source)
    target = tmp_path / "عنوان-مدموج.xlsx"
    result = docx_to_excel(source, target)

    names = list(result.column_names)
    assert "DOC_جدول_1_المبلغ" in names
    assert "DOC_جدول_1_عمود_3" in names
    assert len(names) == 2  # العمودين الرقميين، وعمود البند نص مش رقم


def test_the_index_sums_every_named_column_in_the_merged_title_case(tmp_path) -> None:
    """الفهرس بيجمع كل عمود رقمي بالاسم، والقيمة صح: 5000+3000=8000، 2+4=6."""
    import openpyxl  # noqa: PLC0415 - قراءة الفهرس بعد التصدير

    from omni.export.pdf_workbook import docx_to_excel  # noqa: PLC0415

    source = tmp_path / "عنوان-مدموج.docx"
    _docx_with_a_merged_title_row(source)
    target = tmp_path / "فهرس.xlsx"
    docx_to_excel(source, target)

    index = openpyxl.load_workbook(target)["الفهرس"]
    formulas = [
        str(cell.value)
        for row in index.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value.startswith("=SUM(")
    ]
    assert len(formulas) == 2
    assert all(name in " ".join(formulas) for name in ("DOC_جدول_1_المبلغ", "DOC_جدول_1_عمود_3"))


def test_the_empty_message_never_sits_next_to_a_populated_list() -> None:
    """عيب شكلي (الفريق، ٢١ ديسمبر): «لا يوجد جدول» كانت بتفضل جنب ٣ جداول.

    الإصلاح في المنتج: الحالتين بقوا صفحتين في `QStackedWidget`، وواحدة بس
    بتترسم — فمستحيل الرسالة تظهر مع قايمة مليانة.
    """
    from PySide6.QtWidgets import QApplication  # noqa: PLC0415

    from omni.ui.shell.document_tables import DocumentTables  # noqa: PLC0415

    _app = QApplication.instance() or QApplication([])
    panel = DocumentTables()
    tables = tables_of(_read_docx_inline(MEEZAN))
    assert len(tables) == 3
    panel.show_tables(tables)
    assert panel._pages.currentIndex() == 0
    assert panel.empty.isVisible() is False
    assert panel.chooser.count() == 3

    panel.show_tables([])
    assert panel._pages.currentIndex() == 1
    assert panel.chooser.count() == 0


def _docx_with_a_title_and_no_header(path: Path) -> None:
    """جدول عنوانه مدموج وتحته بيانات على طول — مفيش صف عناوين خالص."""
    import docx  # noqa: PLC0415

    document = docx.Document()
    table = document.add_table(rows=3, cols=2)
    table.cell(0, 0).merge(table.cell(0, 1)).text = "حركة الحساب"
    for row, values in enumerate([["125000.00", "0.00"], ["3000.00", "250.00"]], start=1):
        for column, value in enumerate(values):
            table.cell(row, column).text = value
    document.save(path)


def test_a_table_with_no_header_row_keeps_its_first_row_and_names_columns_by_number(
    tmp_path,
) -> None:
    """بند من مراجعة الفريق (٢١ ديسمبر): الاسم كان بياخد أول قيمة بيانات.

    اللي اتشاف: `DOC_جدول_2_125_000_00` — اسم معرّف فيه رقم مبلغ. السبب إن الصف
    اللي بعد العنوان المدموج (وهو بيانات مش عناوين) كان بيتاخد صف عناوين، فاسم
    العمود بيبقى قيمته، وأول صف بيانات بيضيع كمان.

    المطلوب: الأسماء `DOC_جدول_1_عمود_2`، وعدد الصفوف كلها زي ما هي.
    """
    from omni.export.pdf_workbook import docx_to_excel  # noqa: PLC0415

    source = tmp_path / "بلا-عناوين.docx"
    _docx_with_a_title_and_no_header(source)
    result = docx_to_excel(source, tmp_path / "بلا-عناوين.xlsx")

    assert "DOC_جدول_1_عمود_1" in result.column_names
    assert "DOC_جدول_1_عمود_2" in result.column_names
    assert not [name for name in result.column_names if "125" in name]
    assert result.rows == 2  # الصفين بيانات، مفيش صف اتاكل كعنوان
