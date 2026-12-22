"""كشف بنك ١١ صفحة بيطلع بلوك لكل صفحة، مش ورقة واحدة بـ275 صف.

السبب: جدول بيكمّل في الصفحة اللي بعدها كان بيتلحّم في جدول واحد
(`stitch_multipage`)، وده صح للتحليل ومش صح للتصدير: محمد فتح كشف ١١ صفحة
في تاب «PDF → إكسل» فطلع جدول واحد، ومش عارف فين صفحة ٢ تبدأ.
"""

from __future__ import annotations

from pathlib import Path

from omni.export.pdf_workbook import preview_first_page_tables, read_tables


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
