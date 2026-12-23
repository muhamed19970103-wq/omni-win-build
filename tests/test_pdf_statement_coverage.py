"""تغطية صفحات الكشف: كل صفحة معدودة، والسلسلة بينهم متصلة، ومفيش صفحة ساقطة.

المطابقة على كشف PDF ما تتفتحش لمجرد إن الرصيدين مطابقين: لازم كل صفحة يكون
فيها حركات، ومجموعها يساوي اللي اتقرا، والرصيد يتتابع من آخر صف في صفحة لأول
صف في اللي بعدها. التستات دي بتبني كشوف مصنوعة بحالات مكسورة مقصودة.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from omni.export.pdf_workbook import read_tables
from omni.imports.pdf_statement import review_pdf_statement
from omni.imports.pdf_summary import read_page_coverage


def _pages(
    path: Path,
    *,
    pages: int = 3,
    rows_per_page: int = 2,
    break_at: int | None = None,
    empty_page: int | None = None,
) -> Path:
    """كشف مصنوع متعدد الصفحات، برصيد متتابع من صفحة للتانية."""
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    sheet = canvas.Canvas(str(path), pagesize=A4)
    headers = ("date", "description", "debit", "credit", "balance")
    balance = Decimal("1000.00")
    day = 0
    for page in range(pages):
        left, top, width, height = 55, 780, 100, 22
        body: list[tuple[str, str, str, str, str]] = []
        for _ in range(0 if page == empty_page else rows_per_page):
            day += 1
            if break_at is not None and day == break_at:
                balance += Decimal("500.00")  # كسر مقصود في السلسلة
            balance += Decimal("10.00")
            body.append(
                (f"2026-04-{day:02d}", f"movement {day}", "0.00", "10.00", f"{balance:,.2f}")
            )
        for line in range(len(body) + 2):
            y = top - line * height
            sheet.line(left, y, left + len(headers) * width, y)
        for column in range(len(headers) + 1):
            x = left + column * width
            sheet.line(x, top, x, top - (len(body) + 1) * height)
        for row, cells in enumerate((headers, *body)):
            for column, value in enumerate(cells):
                sheet.drawString(left + column * width + 5, top - row * height - 16, value)
        sheet.showPage()
    sheet.save()
    return path


def test_every_page_is_counted_and_the_chain_links_across_pages(tmp_path: Path) -> None:
    """3 صفحات × صفين: 6 صفوف، وصليتين بين الصفحات، ومفيش مشكلة."""
    source = _pages(tmp_path / "clean.pdf")
    blocks = read_tables(source)
    coverage = read_page_coverage(blocks, review_pdf_statement(blocks))
    assert [count for _page, count in coverage.per_page] == [2, 2, 2]
    assert coverage.total == 6
    assert coverage.chain_links == 2
    assert coverage.complete, coverage.problems


def test_a_page_with_no_rows_is_not_coverage(tmp_path: Path) -> None:
    """صفحة فاضية = الكشف مش متغطي، والبند بيقول أي صفحة."""
    source = _pages(tmp_path / "empty-page.pdf", empty_page=1)
    blocks = read_tables(source)
    coverage = read_page_coverage(blocks, review_pdf_statement(blocks), page_count=3)
    assert not coverage.complete
    assert any("page 2" in problem for problem in coverage.problems)


def test_a_broken_chain_between_pages_stops_the_claim(tmp_path: Path) -> None:
    """رصيد مكسور في نص الكشف = سلسلة مش متصلة، مهما كان عدد الصفوف صح."""
    source = _pages(tmp_path / "broken-chain.pdf", break_at=3)
    blocks = read_tables(source)
    review = review_pdf_statement(blocks)
    coverage = read_page_coverage(blocks, review)
    assert review.balance_breaks >= 1
    assert not coverage.complete
    assert any("balance break" in problem for problem in coverage.problems)
    assert coverage.chain_links == 0
