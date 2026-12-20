"""PDF → Excel: الجداول بتتفرّغ وتتكتب، والربط بالاسم المعرّف مش بالإحداثيات.

الاختبارات دي بتحرس تلات حاجات:
1. الجدول اللي في الـPDF بيوصل خلاياه لإكسل زي ما هي (أرقام أرقام، ونص نص).
2. البلوك ليه **اسم معرّف** في المصنف، وأي صيغة تكتب `=SUM(PDF_جدول_1)` تشتغل.
3. مفيش صيغة بتشاور على خلايا بإحداثياتها (`Sheet2!A1:A40`): أول ما البلوك
   يتحرك الصيغة تتكسر بصمت والقارئ يفتكر الرقم محدّث.
"""

from __future__ import annotations

from pathlib import Path

import openpyxl
import pytest
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle
from typer.testing import CliRunner

from corpus_pdf import _draw as corpus_draw
from corpus_pdf import _register_fonts, _table, shaped
from omni.cli.main import app
from omni.export.pdf_workbook import ExportError, pdf_to_excel, read_tables

# عناوين لاتينية: الخط الافتراضي في reportlab مالوش حروف عربية، فالنص العربي
# بيتطلع رموز بدل حروف. استخراج العربي نفسه متغطي في tests/corpus_pdf.py.
HEADER = ["Description", "Qty", "Price", "Amount"]
FIRST = [["Paper A4", "2", "100.00", "200.00"], ["Toner black", "1", "120.00", "120.00"]]
SECOND = [["Stapler", "4", "10.00", "40.00"], ["Files box", "3", "25.00", "75.00"]]


def _grid(rows: list[list[str]]) -> Table:
    table = Table(rows, colWidths=[200, 50, 80, 90])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.6, colors.black)]))
    return table


def _draw(sheet: canvas.Canvas, flowable: Table, x: float, y: float) -> None:
    _width, height = flowable.wrapOn(sheet, 500, 700)
    flowable.drawOn(sheet, x, y - height)


@pytest.fixture(scope="module")
def two_tables(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Two ruled tables on one page, sharing column widths."""
    path = tmp_path_factory.mktemp("pdfexcel") / "two_tables.pdf"
    sheet = canvas.Canvas(str(path), pagesize=A4)
    height = A4[1]
    _draw(sheet, _grid([HEADER, *FIRST]), 40, height - 80)
    _draw(sheet, _grid([HEADER, *SECOND]), 40, height - 230)
    sheet.showPage()
    sheet.save()
    return path


@pytest.fixture(scope="module")
def no_tables(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A page of prose: nothing to export."""
    path = tmp_path_factory.mktemp("pdfexcel") / "prose.pdf"
    sheet = canvas.Canvas(str(path), pagesize=A4)
    for line in range(12):
        sheet.drawString(60, A4[1] - 80 - line * 18, f"فقرة نصية رقم {line} بلا أي جدول")
    sheet.showPage()
    sheet.save()
    return path


def test_each_table_becomes_a_sheet_with_its_own_defined_name(
    two_tables: Path, tmp_path: Path
) -> None:
    """جدولين → ورقتين، وكل ورقة ليها اسم معرّف على بلوكها."""
    target = tmp_path / "جداول.xlsx"
    result = pdf_to_excel(two_tables, target)

    assert result.names == ["PDF_جدول_1", "PDF_جدول_2"]
    workbook = openpyxl.load_workbook(target)
    # الفهرس + ورقة لكل جدول.
    assert len(workbook.sheetnames) == 3
    first = workbook["جدول 1"]
    assert [first.cell(row=1, column=column).value for column in range(1, 5)] == HEADER
    assert first.cell(row=2, column=1).value == "Paper A4"
    # الرقم رقم: العميل بيجمع في إكسل، والنص «2» مش بيتجمع.
    assert first.cell(row=2, column=2).value == 2
    assert first.cell(row=2, column=4).value == 200
    assert {"Paper A4", "Toner black"} <= {first.cell(row=row, column=1).value for row in (2, 3)}


def test_the_defined_name_covers_the_block_and_nothing_else(
    two_tables: Path, tmp_path: Path
) -> None:
    """الاسم بيغطي خلايا البلوك بالظبط: صيغة `=SUM(الاسم)` تجمع الجدول كله."""
    target = tmp_path / "نطاق.xlsx"
    result = pdf_to_excel(two_tables, target)
    workbook = openpyxl.load_workbook(target)
    reference = workbook.defined_names[result.names[0]].attr_text
    assert reference == "'جدول 1'!$A$1:$D$3", reference
    second = workbook.defined_names[result.names[1]].attr_text
    assert second == "'جدول 2'!$A$1:$D$3", second


def test_no_formula_points_at_a_cell_by_its_coordinates(two_tables: Path, tmp_path: Path) -> None:
    """مفيش `Sheet!A1:B2` في أي خلية: الربط بالاسم المعرّف بس."""
    target = tmp_path / "بلا-إحداثيات.xlsx"
    pdf_to_excel(two_tables, target)
    workbook = openpyxl.load_workbook(target)
    offenders = [
        (worksheet.title, cell.coordinate, cell.value)
        for worksheet in workbook.worksheets
        for row in worksheet.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value.startswith("=") and "!" in cell.value
    ]
    assert offenders == [], offenders


def test_the_block_lands_at_the_chosen_cell_and_other_sheets_stay_as_they_were(
    two_tables: Path, tmp_path: Path
) -> None:
    """لزق في مصنف موجود عند C5: البلوك هناك، والباقي ما اتلمسش."""
    target = tmp_path / "موجود.xlsx"
    workbook = openpyxl.Workbook()
    data = workbook.active
    data.title = "البيانات"
    data["A1"] = "ملاحظة العميل"
    data["A2"] = "سطر مش بيتلمس"
    summary = workbook.create_sheet("ملخص")
    summary["A1"] = "قيمة"
    summary["B1"] = 42
    workbook.save(target)

    result = pdf_to_excel(two_tables, target, sheet="البيانات", cell="C5")

    assert result.names == ["PDF_جدول_1", "PDF_جدول_2"]
    after = openpyxl.load_workbook(target)
    assert after.sheetnames == ["البيانات", "ملخص"]
    assert after["البيانات"]["A1"].value == "ملاحظة العميل"
    assert after["البيانات"]["A2"].value == "سطر مش بيتلمس"
    assert after["ملخص"]["B1"].value == 42
    placed = after["البيانات"]
    assert placed["C5"].value == HEADER[0]
    assert placed["D6"].value == 2, "الكمية تحت عمودها"
    assert placed["F6"].value == 200, "المبلغ تحت عموده"
    assert after.defined_names["PDF_جدول_1"].attr_text == "'البيانات'!$C$6:$F$7"


def test_a_pdf_with_no_tables_writes_nothing(no_tables: Path, tmp_path: Path) -> None:
    """ملف مفيهوش جداول: رسالة واضحة، ومفيش ملف إكسل فاضي بيتسلّم."""
    target = tmp_path / "فاضي.xlsx"
    with pytest.raises(ExportError) as raised:
        pdf_to_excel(no_tables, target)
    assert "مفيش جداول" in str(raised.value)
    assert not target.exists(), "a workbook was written for a file with no tables"


def test_the_block_keeps_the_page_it_came_from(two_tables: Path) -> None:
    """البلوك بيعرف صفحته، عشان أي مراجعة ترجع للأصل."""
    blocks = read_tables(two_tables)
    assert [block.pages for block in blocks] == [(0,), (0,)]


def test_the_command_line_goes_through_the_same_service(two_tables: Path, tmp_path: Path) -> None:
    """سطر الأوامر بينادي نفس الخدمة: مفيش مسار تصدير تاني بيتفرّع لوحده."""
    target = tmp_path / "من-السطر.xlsx"
    outcome = CliRunner().invoke(app, ["pdf-excel", str(two_tables), "--out", str(target)])
    assert outcome.exit_code == 0, outcome.output
    assert target.exists()
    workbook = openpyxl.load_workbook(target)
    names = set(workbook.defined_names)
    assert {"PDF_جدول_1", "PDF_جدول_2"} <= names, names


def test_the_command_line_refuses_a_pdf_with_no_tables(no_tables: Path, tmp_path: Path) -> None:
    """نفس الرفض من سطر الأوامر، وبرسالة، مش أثر استثناء."""
    target = tmp_path / "مرفوض.xlsx"
    outcome = CliRunner().invoke(app, ["pdf-excel", str(no_tables), "--out", str(target)])
    assert outcome.exit_code == 2
    assert "مفيش جداول" in outcome.output
    assert not target.exists()


def test_arabic_cells_arrive_as_words_not_as_drawn_shapes(tmp_path: Path) -> None:
    """العربي بيتكتب في إكسل كلامًا مقروءًا، مش أشكال تقديمية مقلوبة.

    الـPDF بيرجّع العربي مرسومًا (ﺍﻟﺒﻴﺎﻥ) وبترتيب بصري. لو دخل إكسل كده، العميل
    بيقرا كلامًا مقلوبًا؛ الخدمة بترجّعه لحروفه وترتيبه المنطقي، والأرقام
    بتفضل مقروءة من الشمال لليمين.
    """
    source = tmp_path / "عربي.pdf"
    _register_fonts()
    header = [shaped("البيان"), shaped("مدين"), shaped("دائن")]
    rows = [[shaped("إيجار"), "12,500.00", "0.00"], [shaped("مرتجع"), "0.00", "1,200.50"]]
    sheet = canvas.Canvas(str(source), pagesize=A4)
    corpus_draw(sheet, _table([header, *rows], widths=[160, 90, 90]), 50, A4[1] - 100)
    sheet.showPage()
    sheet.save()

    blocks = read_tables(source)
    assert len(blocks) == 1
    assert blocks[0].header == ["البيان", "مدين", "دائن"]
    assert [row[0] for row in blocks[0].rows] == ["إيجار", "مرتجع"]
    assert blocks[0].rows[0][1:] == ["12,500.00", "0.00"], "الأرقام زي ما هي"


def test_the_index_is_a_view_over_the_names(two_tables: Path, tmp_path: Path) -> None:
    """الفهرس أول ورقة: لينك لكل جدول، ومجاميع الأعمدة من الأسماء المعرّفة."""
    target = tmp_path / "فهرس.xlsx"
    pdf_to_excel(two_tables, target)
    workbook = openpyxl.load_workbook(target)
    assert workbook.sheetnames[0] == "الفهرس"
    index = workbook["الفهرس"]
    titles = [index.cell(row=1, column=column).value for column in range(1, 5)]
    assert titles == ["الجدول", "الصفحة", "الصفوف", "الأعمدة"]
    for row, sheet_title in enumerate(["جدول 1", "جدول 2"], start=2):
        cell = index.cell(row=row, column=1)
        assert cell.value == sheet_title
        assert cell.hyperlink is not None
        assert sheet_title in str(cell.hyperlink.location)
    formulas = {
        index.cell(row=row, column=3).value
        for row in range(1, index.max_row + 1)
        if isinstance(index.cell(row=row, column=3).value, str)
    }
    assert "=SUM(PDF_جدول_1_Amount)" in formulas, formulas
    assert "=SUM(PDF_جدول_2_Amount)" in formulas, formulas


def test_every_numeric_column_gets_its_own_name(two_tables: Path, tmp_path: Path) -> None:
    """اسم لكل عمود رقمي: `=SUM(PDF_جدول_1_Amount)` بيجمع عمود المبلغ بس."""
    target = tmp_path / "أعمدة.xlsx"
    pdf_to_excel(two_tables, target)
    workbook = openpyxl.load_workbook(target)
    names = set(workbook.defined_names)
    for name in ("PDF_جدول_1_Amount", "PDF_جدول_1_Qty", "PDF_جدول_1_Price"):
        assert name in names, names
    assert workbook.defined_names["PDF_جدول_1_Amount"].attr_text == "'جدول 1'!$D$2:$D$3"
    assert workbook.defined_names["PDF_جدول_1_Price"].attr_text == "'جدول 1'!$C$2:$C$3"
    # العمود النصي مالهوش اسم: مفيش مجموع لنص.
    assert "PDF_جدول_1_Description" not in names
