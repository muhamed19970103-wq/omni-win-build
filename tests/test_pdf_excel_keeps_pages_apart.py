"""كشف بنك ١١ صفحة بيطلع بلوك لكل صفحة، مش ورقة واحدة بـ275 صف.

السبب: جدول بيكمّل في الصفحة اللي بعدها كان بيتلحّم في جدول واحد
(`stitch_multipage`)، وده صح للتحليل ومش صح للتصدير: محمد فتح كشف ١١ صفحة
في تاب «PDF → إكسل» فطلع جدول واحد، ومش عارف فين صفحة ٢ تبدأ.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from pypdf import PdfReader

from omni.export.pdf_workbook import preview_first_page_tables, read_tables
from omni.imports.pdf_statement import review_pdf_statement


def _statement(path: Path, *, pages: int = 3) -> Path:
    """كشف مصنوع: نفس صف العناوين في كل صفحة، وصف حركة واحد تحته."""
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415 - عند الحاجة بس
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    sheet = canvas.Canvas(str(path), pagesize=A4)
    left, right = 55, 555
    columns = 5
    for page in range(pages):
        top = 780
        rows = 3  # سطر عناوين + سطرين حركة
        height = 22
        for line in range(rows + 1):
            sheet.line(left, top - line * height, right, top - line * height)
        for column in range(columns + 1):
            x = left + column * (right - left) / columns
            sheet.line(x, top, x, top - rows * height)
        for column, title in enumerate(("date", "description", "debit", "credit", "balance")):
            sheet.drawString(left + 6 + column * 100, top - 16, title)
        for row in range(1, rows):
            y = top - row * height - 16
            sheet.drawString(left + 6, y, f"2026-08-{page + 1:02d}")
            sheet.drawString(left + 106, y, f"row {row} page {page + 1}")
            sheet.drawString(left + 206, y, "1,250.00")
            sheet.drawString(left + 306, y, "0.00")
            sheet.drawString(left + 406, y, "9,000.00")
        sheet.showPage()
    sheet.save()
    return path


def test_a_statement_that_repeats_its_header_comes_out_page_by_page(tmp_path: Path) -> None:
    """٣ صفحات بنفس العناوين: ٣ بلوكات، وكل واحد على صفحته."""
    blocks = read_tables(_statement(tmp_path / "statement.pdf"))
    assert len(blocks) == 3
    assert [block.pages for block in blocks] == [(0,), (1,), (2,)]
    assert all(block.rows for block in blocks)


def test_first_page_preview_matches_the_full_reader(tmp_path: Path) -> None:
    """The fast bank preview returns first-page tables, not different extraction rules."""
    source = _statement(tmp_path / "statement.pdf")
    assert preview_first_page_tables(source) == read_tables(source)[:1]


class _FirstPageLineMissingError(AssertionError):
    """The first-page movement exists in the PDF text but not in the review."""


class _PageTenDateMissingError(AssertionError):
    """The transaction date exists in the PDF text but was lost in extraction."""


def _ledger_with_boundary_lines(path: Path, *, orphan_line: bool = False) -> Path:
    """Synthetic ruled ledger with a line or a transaction date outside the grid."""
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415 - only generate on demand
    from reportlab.pdfgen import canvas  # noqa: PLC0415 - only generate on demand

    sheet = canvas.Canvas(str(path), pagesize=A4)
    headers = ("date", "description", "debit", "credit", "balance")
    for page in range(1, 12):
        left, top, width, height = 90, 780, 92, 22
        opening = 500 + (page - 1) * 4 + (19 if orphan_line and page > 1 else 0)
        body = (
            (f"2026-08-{page * 2 - 1:02d}", f"movement {page}", "0", "7", str(opening + 7)),
            (f"2026-08-{page * 2:02d}", f"charge {page}", "3", "0", str(opening + 4)),
        )
        for line in range(len(body) + 2):
            y = top - line * height
            sheet.line(left, y, left + len(headers) * width, y)
        for column in range(len(headers) + 1):
            x = left + column * width
            sheet.line(x, top, x, top - (len(body) + 1) * height)
        for row, cells in enumerate((headers, *body)):
            for column, value in enumerate(cells):
                x = left + column * width + 5
                if not orphan_line and page == 10 and row == 1 and column == 0:
                    x = 20  # This date is printed beside its row, outside the ruled cell.
                sheet.drawString(x, top - row * height - 16, value)
        if orphan_line and page == 1:
            orphan = ("2026-08-02", "edge movement", "0", "19", "523")
            for column, value in enumerate(orphan):
                sheet.drawString(left + column * width + 5, top - 90, value)
        sheet.showPage()
    sheet.save()
    return path


@pytest.mark.xfail(
    strict=True,
    raises=_FirstPageLineMissingError,
    reason="DF-275: a movement-like line below the first-page grid is not extracted",
)
def test_first_page_pdf_review_retains_the_financial_line_outside_the_grid(tmp_path: Path) -> None:
    source = _ledger_with_boundary_lines(tmp_path / "synthetic-statement.pdf", orphan_line=True)
    text = PdfReader(source).pages[0].extract_text()
    assert "edge movement" in text
    assert "523" in text
    review = review_pdf_statement(read_tables(source))
    assert any(row.description == "movement 1" for row in review.rows)
    if not any(row.description == "edge movement" and row.credit == 19 for row in review.rows):
        raise _FirstPageLineMissingError("page-one text has the financial line; the review lost it")


@pytest.mark.xfail(
    strict=True,
    raises=_PageTenDateMissingError,
    reason="DF-276: a printed transaction date beside a page-ten row does not enter its cell",
)
def test_page_ten_pdf_review_retains_the_printed_date_of_the_boundary_row(tmp_path: Path) -> None:
    source = _ledger_with_boundary_lines(tmp_path / "synthetic-statement.pdf")
    text = PdfReader(source).pages[9].extract_text()
    assert "2026-08-19" in text
    assert "movement 10" in text
    blocks = read_tables(source)
    page_ten = [block for block in blocks if block.pages == (9,)]
    assert page_ten
    assert any("movement 10" in cells for block in page_ten for cells in block.rows)
    review = review_pdf_statement(blocks)
    assert any(row.description == "movement 9" for row in review.rows)
    assert any(row.description == "movement 11" for row in review.rows)
    matches = [row for row in review.rows if row.description == "movement 10"]
    if not matches:
        raw = next(cells for block in page_ten for cells in block.rows if "movement 10" in cells)
        assert not raw[page_ten[0].header.index("date")].strip()
        assert review.unreadable == 1
        assert review.balance_breaks == 1
        raise _PageTenDateMissingError("page-ten row survives, but its printed date does not")
    assert [row.day for row in matches] == [date(2026, 8, 19)]
    assert review.unreadable == 0
    assert review.balance_breaks == 0


def test_page_footer_cannot_be_joined_into_the_last_transaction_date(tmp_path: Path) -> None:
    """DF-276: horizontally adjacent, vertically separate text is not one word."""
    from reportlab.pdfbase.pdfmetrics import stringWidth  # noqa: PLC0415
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    source = tmp_path / "synthetic-page-boundary.pdf"
    sheet = canvas.Canvas(str(source), pagesize=(610, 805))
    columns = ("balance", "credit", "debit", "description", "date")
    left, top, width, height = 50, 760, 100, 22
    for page in range(1, 12):
        day = f"2026-07-{page:02d}"
        for row in range(3):
            y = top - row * height
            sheet.line(left, y, left + len(columns) * width, y)
        for column in range(len(columns) + 1):
            x = left + column * width
            sheet.line(x, top, x, top - 2 * height)
        for column, values in enumerate(
            zip(columns, (str(500 + page * 7), "7", "0", f"payment {page}", day), strict=True)
        ):
            x = left + column * width + 5
            sheet.drawString(x, top - 16, values[0])
            sheet.drawString(x, top - height - 16, values[1])
        if page == 10:
            date_x = left + (len(columns) - 1) * width + 5
            footer_x = date_x + stringWidth(day, "Helvetica", 12)
            sheet.drawString(footer_x, top - 88, "10")
        sheet.showPage()
    sheet.save()
    review = review_pdf_statement(read_tables(source))
    assert len(review.rows) == 11
    assert review.rows[9].day == date(2026, 7, 10)
    assert review.rows[9].description == "payment 10"
    assert review.unreadable == 0
    assert review.balance_breaks == 0
