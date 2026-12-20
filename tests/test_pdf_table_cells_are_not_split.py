"""جدول ٣ أعمدة لازم يفضل ٣ أعمدة، مهما كان في الخلية كلام.

العيب اللي الملف ده بيحرسه (اتلقط من الفريق): جدول `Account Name · Debit · Credit`
طلع **٦ أعمدة**، وكل كلمة في خلية بقت خلية لوحدها:

    ['Rent','Expense','', '5,000.00','0.00','']   ← المفروض ['Rent Expense','5,000.00','0.00']

السبب: الكاشف النصّي بيقسّم على المسافات، وفي خانة الاسم كل صف كلمتين بنفس
المواضع، فبقى يشوف عمود زيادة. الحكم الصح هو **الحدود المرسومة**: عدد الأعمدة
اللي في الملف، وكلمات العمود تتجمّع في خلية واحدة بمسافة.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle

from corpus_pdf import ARABIC_FONT_NAME, _register_fonts, shaped
from omni.extract import tables as tables_module
from omni.extract.grid_finder import FoundTable
from omni.extract.tables import detect_page_tables
from omni.pdf.document import PdfDocument

HEADER = ["Account Name", "Debit", "Credit"]
ROWS = [
    ["Rent Expense", "5,000.00", "0.00"],
    ["Cash Account", "0.00", "6,200.00"],
    ["Utilities Expense", "1,200.00", "0.00"],
    ["Salaries Payable", "3,400.00", "0.00"],
]
COLUMNS = ((40.0, 300.0), (300.0, 400.0), (400.0, 500.0))


@pytest.fixture
def ruled_pdf(tmp_path: Path) -> Path:
    """جدول ٣ أعمدة بخطوط: العناوين والأرقام مرسومة كلمات منفصلة."""
    path = tmp_path / "three-columns.pdf"
    sheet = canvas.Canvas(str(path), pagesize=A4)
    top = A4[1] - 80
    row_height = 20.0
    bottom = top - row_height * (len(ROWS) + 1)
    sheet.setLineWidth(0.6)
    for left, _right in COLUMNS:
        sheet.line(left, top, left, bottom)
    sheet.line(COLUMNS[-1][1], top, COLUMNS[-1][1], bottom)
    y = top
    sheet.line(40, y, 500, y)
    for values in [HEADER, *ROWS]:
        y -= row_height
        sheet.line(40, y, 500, y)
        sheet.drawString(46, y + 6, values[0])
        sheet.drawRightString(390, y + 6, values[1])
        sheet.drawRightString(490, y + 6, values[2])
    sheet.showPage()
    sheet.save()
    return path


def _ruled_box(page: object) -> tuple[float, float, float, float]:
    """صندوق الجدول المرسوم كما لقاه الكاشف نفسه (إحداثيات الصفحة من فوق)."""
    from omni.extract.grid_finder import find_ruled_tables  # noqa: PLC0415 - للمساعدة بس

    found = find_ruled_tables(page.get_drawings(), page.get_text("words"))  # type: ignore[attr-defined]
    assert found, "الجدول المرسوم مش موجود في الصفحة"
    return found[0].bbox


def _six_column_table(box: tuple[float, float, float, float]) -> FoundTable:
    """اللي الكاشف النصّي بيرجّعه على الملف ده: كل كلمة عمود."""
    cells = [
        ["Account", "Name", "", "Debit", "", "Credit"],
        ["Rent", "Expense", "", "5,000.00", "0.00", ""],
        ["Cash", "Account", "0.00", "", "", "6,200.00"],
        ["Utilities", "Expense", "1,200.00", "", "", "0.00"],
        ["Salaries", "Payable", "3,400.00", "", "", "0.00"],
    ]
    return FoundTable(bbox=box, cells=cells, header=tuple(cells[0]))


def test_a_ruled_three_column_table_stays_three_columns(
    ruled_pdf: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الحدود بتحكم: ٣ أعمدة، وكل خلية نصها كامل، والأرقام تحت أعمدتها."""
    document = PdfDocument(ruled_pdf)
    page = document[0]
    box = _ruled_box(page)
    monkeypatch.setattr(tables_module, "find_ruled_tables", lambda *_a, **_k: [])
    monkeypatch.setattr(
        tables_module, "find_text_tables", lambda *_a, **_k: [_six_column_table(box)]
    )

    found = detect_page_tables(page, 1)
    assert found, "مفيش جدول اتلقى أصلًا"
    table = found[0]
    assert len(table.cells[0]) == 3, f"الأعمدة: {len(table.cells[0])} — {table.cells[0]}"
    assert table.cells[0] == HEADER
    body = {tuple(row) for row in table.cells[1:]}
    assert ("Rent Expense", "5,000.00", "0.00") in body, body
    assert ("Cash Account", "0.00", "6,200.00") in body, body


def test_the_rules_beat_a_wider_finder_grid(
    ruled_pdf: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """حتى لو الكاشف رجّع أعمدة أكتر، عدد الأعمدة هو اللي في الملف."""
    document = PdfDocument(ruled_pdf)
    page = document[0]
    six = _six_column_table(_ruled_box(page))
    monkeypatch.setattr(tables_module, "find_ruled_tables", lambda *_a, **_k: [six])

    found = detect_page_tables(page, 1)
    assert found
    assert len(found[0].cells[0]) == 3, f"الأعمدة: {len(found[0].cells[0])}"
    assert found[0].cells[0] == HEADER


#: كشوف البوابات والملفات الحكومية بتترسم برمجيًا: كل كلمة موضعها، ومفيش خطوط.
DRAWN_ROWS = [
    ("Account Name", "Debit", "Credit"),
    ("Rent Expense", "5,000.00", "0.00"),
    ("Cash Account", "0.00", "6,200.00"),
    ("Utilities Expense", "1,200.00", "0.00"),
    ("Salaries Payable", "3,400.00", "0.00"),
]


def _drawn_pdf(
    path: Path, rows: list[tuple[str, str, str]], *, right_to_left: bool = False
) -> Path:
    """جدول مرسوم بلا خطوط: كل كلمة بتترسم لوحدها، والأعمدة بمواضعها."""
    if right_to_left:
        # خط عربي حقيقي: الخط الافتراضي في reportlab مالوش حروف عربية.
        _register_fonts()
        sheet = canvas.Canvas(str(path), pagesize=A4, bottomup=1)
        sheet.setFont(ARABIC_FONT_NAME, 10)
    else:
        sheet = canvas.Canvas(str(path), pagesize=A4)
    y = A4[1] - 90
    for label, debit, credit in rows:
        if right_to_left:
            sheet.drawRightString(280, y, shaped(label))
            sheet.drawRightString(380, y, debit)
            sheet.drawRightString(480, y, credit)
        else:
            sheet.drawString(40, y, label)
            sheet.drawRightString(330, y, debit)
            sheet.drawRightString(430, y, credit)
        y -= 20
    sheet.showPage()
    sheet.save()
    return path


def _tables_in(path: Path) -> list:
    from omni.extract import ExtractOptions, extract_document  # noqa: PLC0415

    return list(extract_document(path, ExtractOptions(ocr=False)).report.tables)


def test_a_drawn_table_keeps_three_columns(tmp_path: Path) -> None:
    """PDF مرسوم برمجيًا (بلا خطوط): «Rent Expense» خلية واحدة، والرقم تحت عموده."""
    path = _drawn_pdf(tmp_path / "drawn-en.pdf", DRAWN_ROWS)
    tables = _tables_in(path)
    assert tables, "مفيش جدول اتلقى في الملف المرسوم"
    cells = tables[0].cells
    assert len(cells[0]) == 3, f"الأعمدة: {len(cells[0])} — {cells[0]}"
    assert cells[0] == ["Account Name", "Debit", "Credit"]
    assert ["Rent Expense", "5,000.00", "0.00"] in cells
    assert ["Cash Account", "0.00", "6,200.00"] in cells


def test_a_drawn_arabic_table_keeps_three_columns(tmp_path: Path) -> None:
    """نفس الحالة بالعربي: «ض.ق.م المستحقة» خلية واحدة، والأرقام تحت أعمدتها."""
    rows = [
        ("البيان", "مدين", "دائن"),
        ("النقدية بالصندوق", "125,000.00", "0.00"),
        ("ض.ق.م المستحقة", "0.00", "10,032.40"),
        ("رأس المال", "0.00", "90,000.00"),
        ("إيجار المقر", "12,500.00", "0.00"),
    ]
    path = _drawn_pdf(tmp_path / "drawn-ar.pdf", rows, right_to_left=True)
    tables = _tables_in(path)
    assert tables, "مفيش جدول اتلقى في الملف العربي المرسوم"
    cells = tables[0].cells
    assert len(cells[0]) == 3, f"الأعمدة: {len(cells[0])} — {cells[0]}"
    # الخلايا بتوصل بأشكال العرض وبترتيب بصري (زي أي عربي من PDF)؛ اللي بيتحول
    # لنص منطقي هو طبقة إكسل (`_logical`)، فالتست بيقيس نفس اللي محمد هيشوفه.
    from omni.export.pdf_workbook import _logical  # noqa: PLC0415 - نفس تحويل المنتج

    flat = [_logical(" ".join(row)) for row in cells]
    assert any("ض.ق.م المستحقة" in line for line in flat), flat
    assert any("10,032.40" in line for line in flat), flat


@pytest.mark.xfail(
    strict=True,
    reason=(
        "الملف العربي المرسوم بيتقرا ٣ أعمدة صح، بس أول صفين (العنوان و«النقدية "
        "بالصندوق») بيسقطوا: التجميع بيتحاذى على أول خانة، وفي العربي الخانة "
        "الأولى هي اللي بتطول وتقصر مع طول الاسم، فالبلوك بيبدأ من الصف التالت. "
        "مقيس 2026-12-20 على drawn-ar.pdf: 3 صفوف بدل 5. البند مفتوح في التقرير."
    ),
)
def test_the_whole_drawn_arabic_table_survives(tmp_path: Path) -> None:
    """الحارس اللي بيسقط دلوقتي: كل صفوف الجدول العربي المرسوم موجودة."""
    rows = [
        ("البيان", "مدين", "دائن"),
        ("النقدية بالصندوق", "125,000.00", "0.00"),
        ("ض.ق.م المستحقة", "0.00", "10,032.40"),
        ("رأس المال", "0.00", "90,000.00"),
        ("إيجار المقر", "12,500.00", "0.00"),
    ]
    path = _drawn_pdf(tmp_path / "drawn-ar-all.pdf", rows, right_to_left=True)
    tables = _tables_in(path)
    assert tables
    assert len(tables[0].cells) == len(rows), f"الصفوف: {len(tables[0].cells)} من {len(rows)}"


def test_a_word_like_ruled_table_still_reads_as_three_columns(tmp_path: Path) -> None:
    """ضمان عدم انحدار: نفس الجدول بخطوط (زي اللي بيطلع من وورد) لازم يفضل صح."""
    path = tmp_path / "word-like-en.pdf"
    sheet = canvas.Canvas(str(path), pagesize=A4)
    grid = Table([list(row) for row in DRAWN_ROWS], colWidths=[220, 90, 90])
    grid.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.6, colors.black)]))
    _width, height = grid.wrapOn(sheet, 500, 700)
    grid.drawOn(sheet, 40, A4[1] - 90 - height)
    sheet.showPage()
    sheet.save()
    tables = _tables_in(path)
    assert tables
    assert len(tables[0].cells[0]) == 3, tables[0].cells[0]
    assert ["Rent Expense", "5,000.00", "0.00"] in tables[0].cells
