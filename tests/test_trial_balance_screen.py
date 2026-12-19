"""بطاقة ميزان المراجعة في تاب الإقفال الشهري: العرض والتصدير بنفس ترتيب الشاشة.

الاختبار بيقيس اللي محمد بيشوفه: سطر المطابقة بالأرقام، وجدول فيه سطر لكل حساب،
وصف الإجمالي مش من الحسابات، وملف إكسل فيه نفس الصفوف بنفس الترتيب. والضابط
السلبي: ملف مش ميزان مراجعة مايتقالش عليه ميزان، والتصدير بيرفض.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import polars as pl
from openpyxl import load_workbook
from PySide6.QtWidgets import QApplication

from omni.analysis.trial_balance import parse_amount
from omni.branding.catalog import t
from omni.ui.shell.month_end_screen import BALANCE_EXPORT_HEADERS, MonthEndScreen


@pytest.fixture(scope="module")
def app() -> QApplication:
    """A QApplication for the offscreen widget tests."""
    existing = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing
    return QApplication([])


@pytest.fixture
def screen(app: QApplication) -> MonthEndScreen:  # noqa: ARG001 - the app must exist first
    widget = MonthEndScreen("light")
    widget.resize(1180, 900)
    return widget


def _odoo() -> pl.DataFrame:
    """تصدير Odoo: عناوين بلغتين، فواصل آلاف، والسالب بين قوسين، وصف إجمالي."""
    return pl.DataFrame(
        {
            "Code/الرمز": ["101000", "102000", "201000", "301000", "401000", "501000", ""],
            "Account/اسم الحساب": [
                "الصندوق",
                "البنك",
                "موردون",
                "رأس المال",
                "إيرادات",
                "رواتب",
                "Total/الإجمالي",
            ],
            "Debit/مدين": [
                "5,000.00",
                "12,000.00",
                "0.00",
                "0.00",
                "0.00",
                "3,000.00",
                "20,000.00",
            ],
            "Credit/دائن": [
                "0.00",
                "0.00",
                "8,000.00",
                "9,000.00",
                "3,000.00",
                "0.00",
                "20,000.00",
            ],
            "Balance/الرصيد": [
                "5,000.00",
                "12,000.00",
                "(8,000.00)",
                "(9,000.00)",
                "(3,000.00)",
                "3,000.00",
                "0.00",
            ],
        }
    )


def test_the_screen_says_whether_it_balances_with_the_numbers(screen: MonthEndScreen) -> None:
    """سطر المطابقة بيقول مدين ودائن والفرق، مش «تمام»."""
    report = screen.load_balance_from_frame(_odoo(), source="odoo-trial-balance.csv")
    assert report.usable is True
    text = screen._balance_summary.text()
    assert "20,000.00" in text
    assert "مطابق" in text
    # صف الإجمالي مش حساب على الشاشة.
    names = [row[1] for row in screen.balance_rows]
    assert "Total/الإجمالي" not in names
    assert len(screen.balance_rows) == 6


def test_the_table_shows_one_row_per_account_in_file_order(screen: MonthEndScreen) -> None:
    """الترتيب هو ترتيب الملف: الصندوق قبل البنك، وكل صف فيه أرقامه."""
    screen.load_balance_from_frame(_odoo())
    assert [row[1] for row in screen.balance_rows] == [
        "الصندوق",
        "البنك",
        "موردون",
        "رأس المال",
        "إيرادات",
        "رواتب",
    ]
    first = screen.balance_rows[0]
    assert first[0] == "101000"
    assert first[3] == "5,000.00"
    assert first[6] == t("shell.balance.side.debit")
    # الموردون رصيدهم سالب في الملف، فجانبهم دائن.
    vendors = screen.balance_rows[2]
    assert vendors[6] == t("shell.balance.side.credit")


def test_the_export_carries_the_screen_rows_in_the_screen_order(
    screen: MonthEndScreen, tmp_path: Path
) -> None:
    """الإكسل: نفس العناوين، ونفس الصفوف، ونفس الترتيب، والأرقام أرقام."""
    screen.load_balance_from_frame(_odoo())
    target = tmp_path / "balance.xlsx"
    written = screen.export_balance(target)
    assert written == target
    sheet = load_workbook(target).active
    header = [cell.value for cell in sheet[1]]
    assert header == [t(key) for key in BALANCE_EXPORT_HEADERS]
    body = [[cell.value for cell in row] for row in sheet.iter_rows(min_row=2)]
    assert len(body) == len(screen.balance_rows)
    for written_row, screen_row in zip(body, screen.balance_rows, strict=True):
        assert written_row[0] == screen_row[0]
        assert written_row[1] == screen_row[1]
        # المدين والدائن والرصيد: رقم في إكسل، ونفس قيمة الشاشة.
        for index in (3, 4, 5):
            assert written_row[index] == pytest.approx(parse_amount(screen_row[index]))


def test_a_file_that_is_not_a_trial_balance_is_refused(
    screen: MonthEndScreen, tmp_path: Path
) -> None:
    """الضابط السلبي: جدول بلا مدين ودائن مايتقالش عليه ميزان، ومايتصدّرش."""
    frame = pl.DataFrame({"الاسم": ["أ", "ب"], "القيمة": [1.0, 2.0]})
    report = screen.load_balance_from_frame(frame)
    assert report.usable is False
    assert screen._balance_summary.text() == t("shell.balance.not_a_balance")
    assert screen.balance_rows == []
    assert screen.export_balance(tmp_path / "empty.xlsx") is None
    assert not (tmp_path / "empty.xlsx").exists()
