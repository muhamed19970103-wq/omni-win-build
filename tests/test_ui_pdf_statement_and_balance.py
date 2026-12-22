"""كشف البنك وميزان المراجعة بملف PDF: بيقراوا، ومابيقعوش، ومابيسكتوش.

العيب اللي الاختبار ده بيحرسه (اتلقط بمرور على كل تاب بملف محمد الحقيقي):
- كشف البنك: `statement_rows_from_blocks` بترجّع صفوف خمستها، والشاشة بتعرض
  بتسعة أعمدة، فالعرض كان بيفيض `IndexError: tuple index out of range`
  والشاشة تفضل على «بقرا جداول الكشف…» للأبد.
- ميزان المراجعة: الحوار بقى بياخد PDF، والقراية كانت بترفضه بكود داخلي
  (`OMNI-ING-025`) على شاشة المستخدم.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QFileDialog

from omni.branding.catalog import t
from omni.export.pdf_workbook import TableBlock
from omni.imports.pdf_statement import review_pdf_statement
from omni.ui.app import create_app
from omni.ui.shell.bank_screen import BankScreen
from omni.ui.shell.month_end_screen import MonthEndScreen


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


def test_pdf_bank_review_keeps_both_tables_but_does_not_offer_matching() -> None:
    """Multiple PDF tables are reviewed together; candidates alone cannot prove completeness."""
    header = ["التاريخ", "البيان", "مدين", "دائن", "الرصيد"]
    # New product behavior: incorporate both tables, and never offer reconciliation
    # from candidate PDF rows without completeness evidence.
    review = review_pdf_statement(
        [
            TableBlock("Summary", "Info", ["Account"], [["Example"]], (0,)),
            TableBlock(
                "Later", "Page 2", header, [["-02 سبتمبر-2024", "One", "", "10", "120"]], (1,)
            ),
            TableBlock(
                "Earlier", "Page 1", header, [["2024-سبتمبر-01", "One", "", "10", "110"]], (0,)
            ),
        ]
    )
    assert review.tables == 3
    assert review.movement_tables == 2
    assert [row.day.isoformat() for row in review.rows] == ["2024-09-01", "2024-09-02"]
    assert review.balance_breaks == 0
    panel = BankScreen("light")
    panel._on_pdf_read(review)
    assert panel._table.row_count == 2
    assert panel._summary.text() == t("shell.bank.pdf_check_clean", count=2, issues=0)
    assert panel._rows == []
    assert not panel._run.isEnabled()
    assert panel._open.isEnabled()


def test_pdf_statement_keeps_identical_looking_movements_and_reports_unreadable_rows() -> None:
    """Same date, amount and description do not prove duplicate transactions."""
    block = TableBlock(
        "Movements",
        "Page 1",
        ["التاريخ", "البيان", "مدين", "دائن", "الرصيد"],
        [
            ["2024-09-01", "Same", "", "5", "110"],
            ["2024-09-01", "Same", "", "5", "115"],
            ["bad date", "Unknown", "", "5", "120"],
            ["2024-09-01", "Same", "", "5", "125"],
        ],
        (0,),
    )
    review = review_pdf_statement([block])
    assert len(review.rows) == 3
    assert review.unreadable == 1
    assert review.balance_breaks == 1
    panel = BankScreen("light")
    panel._table.set_page_size(2)
    panel._on_pdf_read(review)
    assert panel._table.row_count == 4
    assert not panel._run.isEnabled()
    assert panel._pdf_jump.isVisibleTo(panel)
    panel._pdf_jump.click()
    assert panel._table.page == 2
    assert panel._status_label.text() == t("shell.bank.pdf_unreadable", row=3)
    panel._pdf_jump.click()
    assert "125" in panel._status_label.text()
    assert "120" in panel._status_label.text()


def test_a_pdf_statement_failure_says_it_in_arabic_and_leaks_no_code() -> None:
    """فشل قراية الـPDF: جملة عربية، ومفيش `OMNI-…` ولا `TypeError` على الشاشة."""
    panel = BankScreen("light")
    panel._on_pdf_failed("OMNI-ING-025: internal reader exploded")
    shown = panel._summary.text()
    assert shown == t("shell.bank.pdf_no_table")
    assert "OMNI-" not in shown
    assert "internal reader" not in shown
    assert panel._open.isEnabled()


def test_trial_balance_refuses_pdf_without_exposing_an_internal_error(monkeypatch) -> None:
    """The picker promises only what it can import; PDF points to the conversion tab."""
    offered: list[str] = []
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *_a, **_k: (offered.append(_a[3]), ("ميزان.pdf", ""))[1]),
    )
    panel = MonthEndScreen("light")
    # Product behavior changed: no candidate table is presented as a complete balance.
    panel.choose_balance()
    assert offered == ["*.xlsx *.xlsm *.csv"]
    assert panel._balance_summary.text() == t("shell.balance.pdf_unsupported")
    assert panel._balance_table.row_count == 0


def test_the_assets_dialog_does_not_offer_a_pdf(monkeypatch) -> None:
    """سجل الأصول لسه إكسل/CSV: الحوار ما بيعرضش صيغة القارئ بيرفضها."""
    offered: list[str] = []
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *_a, **_k: (offered.append(_a[3]), ("", ""))[1]),
    )
    panel = MonthEndScreen("light")
    panel.choose_assets()
    assert offered
    assert ".pdf" not in offered[0]
