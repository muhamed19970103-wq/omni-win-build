"""الرصيدان المطبوعان بيتقروا من عنوانيهما وعموديهما، أو مفيش رقم خالص.

الملف الحقيقي هو اللي فرض الشكل ده: كارت ملخص فوق شبكة الحركات، فيه عنوانان
صريحان ورصيدان في أعمدة تانية غير أعمدة الحركة. الرقم اللي بيتقرا من عنوانه
دليل؛ الرقم اللي بيتحسب من الصفوف تخمين. القياس على كشف حقيقي: الرصيدان
المطبوعان طابقا رصيد أول حركة ناقص حركتها ورصيد آخر حركة، والاتنين مقروءين من
الكارت. التستات هنا بتبني نفس الشكل بعناوين إنجليزية (الخط العربي محتاج تشكيل
في الرسم)، ومسار العناوين العربية مقاس على الملف الحقيقي.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from omni.export.pdf_workbook import read_tables
from omni.imports.pdf_statement import review_pdf_statement
from omni.imports.pdf_summary import check_boundaries, read_statement_boundaries


def _statement(
    path: Path,
    *,
    opening: str | None = "1,500.00",
    closing: str | None = "1,570.00",
    rows: tuple[tuple[str, str, str, str], ...] = (
        ("2026-03-01", "opening transfer", "100.00", "0.00"),
        ("2026-03-02", "charge", "0.00", "30.00"),
        ("2026-03-03", "deposit", "0.00", "140.00"),
    ),
    outside_line: bool = False,
) -> Path:
    """كشف مصنوع: كارت ملخص فوق شبكة حركات، ورصيد كل صف محسوب من اللي قبله."""
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    sheet = canvas.Canvas(str(path), pagesize=A4)
    # الكارت: عنوانان في سطر، وقيمتهما تحتهما في نفس العمودين.
    panel = (
        ("account", "4441", 420),
        ("opening balance", opening, 250),
        ("closing balance", closing, 140),
    )
    for label, value, x in panel:
        sheet.drawString(x, 760, label)
        if value is not None:
            sheet.drawString(x, 740, value)
    # شبكة الحركات، وأرصدتها متتابعة من الرصيد الافتتاحي المطبوع.
    headers = ("date", "description", "debit", "credit", "balance")
    left, top, width, height = 55, 700, 100, 22
    balance = Decimal("1500.00")
    body: list[tuple[str, str, str, str, str]] = []
    for day, description, debit, credit in rows:
        balance += Decimal(credit) - Decimal(debit)
        body.append((day, description, debit, credit, f"{balance:,.2f}"))
    for line in range(len(body) + 2):
        y = top - line * height
        sheet.line(left, y, left + len(headers) * width, y)
    for column in range(len(headers) + 1):
        x = left + column * width
        sheet.line(x, top, x, top - (len(body) + 1) * height)
    for row, cells in enumerate((headers, *body)):
        for column, value in enumerate(cells):
            sheet.drawString(left + column * width + 5, top - row * height - 16, value)
    if outside_line:
        # سطر مالي تحت الشبكة: شكل حركة، ومش جوه أي جدول.
        sheet.drawString(left + 5, top - 140, "2026-03-04  unclassified  12.00  0.00  1,558.00")
    sheet.showPage()
    sheet.save()
    return path


def test_the_printed_balances_are_read_from_their_own_labels(tmp_path: Path) -> None:
    """الرصيدان من عنوانيهما، والمقارنة بأول وآخر حركة تنجح."""
    source = _statement(tmp_path / "statement.pdf")
    boundaries = read_statement_boundaries(source)
    assert boundaries.complete, boundaries.problems
    assert boundaries.opening is not None
    assert boundaries.closing is not None
    assert boundaries.opening.value == Decimal("1500.00")
    assert boundaries.closing.value == Decimal("1570.00")
    check = check_boundaries(boundaries, review_pdf_statement(read_tables(source)))
    assert check is not None
    assert check.opening_expected == Decimal("1500.00")
    assert check.closing_expected == Decimal("1570.00")
    assert check.matches


def test_a_panel_without_labels_is_not_a_balance(tmp_path: Path) -> None:
    """أرقام من غير عنوان مش رصيد: البند بيتقال عليه غير مثبت، ومفيش رقم."""
    source = _statement(tmp_path / "unlabelled.pdf", opening=None, closing=None)
    boundaries = read_statement_boundaries(source)
    assert not boundaries.complete
    assert boundaries.opening is None
    assert boundaries.closing is None
    assert any("opening" in problem for problem in boundaries.problems)
    assert any("closing" in problem for problem in boundaries.problems)
    assert check_boundaries(boundaries, review_pdf_statement(read_tables(source))) is None


def test_a_printed_balance_is_never_taken_from_a_row(tmp_path: Path) -> None:
    """الكارت بيقول رقم والصفوف بتقول غيره: الرقم المطبوع هو اللي يتقال، والفرق يبان."""
    source = _statement(tmp_path / "mismatch.pdf", opening="1,400.00", closing="1,600.00")
    boundaries = read_statement_boundaries(source)
    assert boundaries.opening is not None
    assert boundaries.closing is not None
    assert boundaries.opening.value == Decimal("1400.00")
    check = check_boundaries(boundaries, review_pdf_statement(read_tables(source)))
    assert check is not None
    assert check.opening_expected == Decimal("1500.00")
    assert not check.opening_matches
    assert not check.matches


def test_a_money_line_outside_the_grid_is_surfaced(tmp_path: Path) -> None:
    """سطر مالي بره الشبكة بيتعرض كمرشح، مش بيتحوّل صف ومش بيتسقط."""
    source = _statement(tmp_path / "outside.pdf", outside_line=True)
    boundaries = read_statement_boundaries(source)
    assert boundaries.outside, "the money line below the grid was not surfaced"
    assert "unclassified" in " ".join(boundaries.outside)
    review = review_pdf_statement(read_tables(source))
    assert len(review.rows) == 3, "the line outside the grid is not a row"
    assert boundaries.complete, boundaries.problems
