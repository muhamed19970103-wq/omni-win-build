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


def test_every_row_of_a_drawn_arabic_table_survives(tmp_path: Path) -> None:
    """كل صفوف الجدول العربي المرسوم موجودة — ٥ من ٥، مش ٣.

    الصفوف بتتحدد بالإحداثي y (خط القاعدة)، مش بمحاذاة الخانة الأولى: في
    العربي الخانة الأولى بتطول وتقصر مع طول الاسم، فالمحاذاة كانت بتقطّع
    الجدول لأجزاء وييجي منه جزء بس.
    """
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


def test_a_long_cell_and_an_empty_middle_cell_keep_one_row(tmp_path: Path) -> None:
    """خلية باسم ٣ كلمات جنب خلية قصيرة، وصف فيه خلية فاضية في النص: صف واحد."""
    rows = [
        ("Account Name", "Debit", "Credit"),
        ("Other Receivables From Related Parties", "12,000.00", "0.00"),
        ("Rent", "5,000.00", "0.00"),
        ("Cash Account", "", "6,200.00"),
        ("Utilities Expense", "1,200.00", "0.00"),
    ]
    path = _drawn_pdf(tmp_path / "long-cell.pdf", rows)
    tables = _tables_in(path)
    assert tables, "مفيش جدول اتلقى"
    cells = tables[0].cells
    assert len(cells) == len(rows), f"الصفوف: {len(cells)} من {len(rows)} — {cells}"
    assert all(len(row) == 3 for row in cells), cells
    assert cells[1][0] == "Other Receivables From Related Parties", cells[1]
    assert cells[3] == ["Cash Account", "", "6,200.00"], cells[3]


@pytest.mark.parametrize(
    ("label", "words"),
    [
        ("ض.ق.م المستحقة على الموردين", 4),
        ("ض.ق.م المستحقة على الموردين والمقاولين", 5),
        ("النقدية بالصندوق", 2),
    ],
)
def test_an_arabic_cell_keeps_its_word_order(tmp_path: Path, label: str, words: int) -> None:
    """خلية عربية متعددة الكلمات بترجع بترتيبها المنطقي، مش مقلوبة ولا متقدّمة.

    العيب اللي الفريق لقاه: «ض.ق.م المستحقة على الموردين» رجعت «الموردين ض.ق.م
    المستحقة على» — كلمة اتقدّمت والباقي اتعكس. السبب كان عكس النص كله بعد ما
    الكلمات اتجمعت بصريًا؛ دلوقتي الكلمات بتترتب على x حسب الاتجاه مرة واحدة.
    """
    assert len(label.split()) == words
    rows = [
        ["البيان", "مدين", "دائن"],
        [label, "0.00", "10,032.40"],
        ["النقدية بالصندوق", "125,000.00", "0.00"],
        ["رأس المال", "0.00", "90,000.00"],
    ]
    path = _drawn_pdf(tmp_path / "order.pdf", rows, right_to_left=True)
    tables = _tables_in(path)
    assert tables
    cells = tables[0].cells
    from omni.export.pdf_workbook import _logical  # noqa: PLC0415 - نفس تحويل المنتج

    first_column = [_logical(row[0]) for row in cells]
    assert label in first_column, first_column
    assert len(cells[0]) == 3, cells[0]


def test_a_drawn_header_with_two_word_columns_stays_three(tmp_path: Path) -> None:
    """عمودين عنوانهم كلمتين («Debit Amount») مش معناها إن الجدول ٤ أو ٦ أعمدة."""
    rows = [
        ("Account Name", "Debit Amount", "Credit Amount"),
        ("Rent Expense", "5,000.00", "0.00"),
        ("Cash Account", "0.00", "6,200.00"),
        ("Utilities Expense", "1,200.00", "0.00"),
    ]
    path = _drawn_pdf(tmp_path / "spaces.pdf", rows)
    tables = _tables_in(path)
    assert tables, "مفيش جدول اتلقى"
    cells = tables[0].cells
    assert len(cells[0]) == 3, f"الأعمدة: {len(cells[0])} — {cells[0]}"
    assert cells[0] == ["Account Name", "Debit Amount", "Credit Amount"], cells[0]
    assert ["Rent Expense", "5,000.00", "0.00"] in cells, cells
