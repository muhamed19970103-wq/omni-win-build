"""المادة ٧٠: القراءتين بيتحسبوا، والمطبَّق بيتعرض باسمه، والفرق مكتوب مع الأرقام.

نص المادة: «٥٪ من كل مبلغ **يزيد عن** ١٠٠ جنيه». النص بيحتمل قراءتين مستخدمتين في
السوق: النسبة على المبلغ كله (١٠٠٠ ← ٥٠٫٠٠)، أو على الجزء اللي يزيد عن الحد
(١٠٠٠ ← ٤٥٫٠٠). محمد اتسأل مرتين ومردّش، فالقرار: **مفيش قراءة تتخفى** — الاتنين
بيتحسبوا، والمطبَّق بيتسمى، والفرق مكتوب في نفس المخرَج (شاشة وتقرير)، والحزمة
تفضل `verified: false`.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from omni.fiscal import taxcase
from omni.fiscal import withholding as wht

CASE = "wht_non_commercial_professions"


def _rule() -> wht.WithholdingRule:
    return wht.WithholdingRule(
        payment_type="non_commercial_professions",
        rate=Decimal("0.05"),
        threshold=Decimal("100"),
        source_id="eg-income-tax-law-91-2005",
        citation="Article (70)",
    )


def test_both_readings_are_computed_on_a_thousand() -> None:
    """١٠٠٠ جنيه: ٥٠٫٠٠ على الكل، و٤٥٫٠٠ على الزيادة، والفرق ٥٫٠٠."""
    bases = wht.both_bases(Decimal("1000"), _rule())

    assert bases.whole == Decimal("50.00")
    assert bases.excess == Decimal("45.00")
    assert bases.difference == Decimal("5.00")
    assert bases.applied == "whole", "the applied reading has to be named, not implied"


def test_the_note_names_the_applied_reading_and_the_difference() -> None:
    """السطر اللي بيقراه المستخدم: المادة، الفرق، والأساس المعروض."""
    note = wht.both_bases(Decimal("1000"), _rule()).note_ar("70")

    assert "المادة 70" in note
    assert "5.00" in note
    assert "1000.00" in note
    assert wht.BASIS_AR["whole"] in note
    assert "تأكيد المحاسب" in note


def test_at_or_below_the_threshold_there_are_no_two_readings() -> None:
    """عند الحد نفسه مفيش خصم أصلًا، فالسطر مايتكتبش — الصفر مش خلاف."""
    for amount in ("100", "99", "0"):
        bases = wht.both_bases(Decimal(amount), _rule())
        assert bases.whole == Decimal("0")
        assert bases.excess == Decimal("0")
        assert bases.note_ar() == "", amount


def test_the_case_carries_the_other_reading_and_the_note() -> None:
    """الطبقة اللي الشاشة والتقرير بيقروا منها: الرقم التاني في التفاصيل، والسطر في الملاحظات."""
    outcome = taxcase.compute_case(CASE, {"amount": "1000", "day": "2026-12-01"})

    assert outcome.tax == Decimal("50.00"), "the applied reading changed silently"
    other = outcome.detail["other_reading"]
    assert other["basis"] == "excess"
    assert other["tax"] == "45.00"
    assert other["difference"] == "5.00"
    assert other["applied_basis"] == "whole"
    assert any("المادة 70" in note for note in outcome.notes_ar), outcome.notes_ar
    assert outcome.verified is False, "the pack is not approved, and this must not claim otherwise"


@pytest.mark.parametrize("amount", ["1000", "250.50", "5000"])
def test_the_applied_figure_still_equals_the_plain_computation(amount: str) -> None:
    """الرقم المعروض هو نفس اللي `compute` بيطلعه — مفيش حساب تالت مخترع."""
    rule = _rule()
    bases = wht.both_bases(Decimal(amount), rule)
    assert bases.whole == wht.compute(Decimal(amount), rule)


def test_the_note_reaches_the_word_and_excel_exports(tmp_path: Path) -> None:
    """السطر مع الأرقام في المخرَج نفسه، مش في هامش: docx و xlsx الاتنين."""
    import zipfile  # noqa: PLC0415 - the reader for the docx export

    import openpyxl  # noqa: PLC0415 - the reader for the workbook export

    from omni.reporting import tax_report  # noqa: PLC0415 - the export path

    # التقرير بينسخ مستند المصدر من الجذر الحقيقي، فالتست بيبني في جذر المستودع.
    root = Path(__file__).resolve().parents[1]
    outcome = taxcase.compute_case(CASE, {"amount": "1000", "day": "2026-12-01"})
    inputs = {"amount": "1000", "day": "2026-12-01"}

    written = tax_report.write_tax_report(outcome, inputs, out=tmp_path / "tax.docx", root=root)
    document = zipfile.ZipFile(written.path).read("word/document.xml").decode("utf-8")
    assert "المادة 70" in document, "the Word export dropped the note"
    assert "5.00" in document

    workbook = tax_report.write_tax_report(outcome, inputs, out=tmp_path / "tax.xlsx", root=root)
    sheet = openpyxl.load_workbook(workbook.path)
    cells = [
        str(value)
        for page in sheet.worksheets
        for row in page.iter_rows(values_only=True)
        for value in row
        if value is not None
    ]
    assert any("المادة 70" in cell for cell in cells), "the Excel export dropped the note"


def test_the_screen_prints_the_same_line() -> None:
    """الشاشة بتقرا نفس الملاحظات، فالسطر بيظهر فيها — من غير مسار تاني للأرقام."""
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication  # noqa: PLC0415 - Qt only in this test

    from omni.ui.shell.tax_screen import TaxScreen  # noqa: PLC0415 - same

    application = QApplication.instance() or QApplication([])
    assert application is not None
    screen = TaxScreen("light", root=Path(__file__).resolve().parents[1])
    try:
        screen.set_case(CASE)
        screen.set_value("amount", "1000")
        screen.set_value("day", "2026-12-01")
        outcome = screen.compute()
        assert outcome is not None
        shown = screen.notes.text()
    finally:
        screen.deleteLater()
    assert "المادة 70" in shown, shown
    assert "5.00" in shown, shown
