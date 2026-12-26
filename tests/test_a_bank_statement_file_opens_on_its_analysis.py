"""ملف كشف البنك بيتحلّل على الجدول المستورد: الحركة، وتتابع الرصيد صف بصف.

نفس طلب «ميزان المراجعة / كشف البنك كنوع ملف»: الملف اللي بيتعرف عليه إنه
كشف بنك بيتفتح على تاب «كشف البنك والمطابقة» وفيه تحليل حقيقي — مش شبكة عامة،
ومش استيراد تاني لملف تاني.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import openpyxl

from omni.desktop import build_window

HEADER = ("التاريخ", "البيان", "مدين", "دائن", "الرصيد")
SOUND_ROWS = (
    ("2026-08-01", "رصيد افتتاحي", 0, 0, 10000.00),
    ("2026-08-03", "إيداع عميل", 5000.00, 0, 15000.00),
    ("2026-08-05", "شيك مورد", 0, 2000.00, 13000.00),
    ("2026-08-09", "تحويل بنكي", 1500.00, 0, 14500.00),
)
#: الرصيد الرابع مكسور: 13,000 + 1,500 = 14,500، والملف بيقول 14,900.
BROKEN_ROWS = (*SOUND_ROWS[:3], ("2026-08-09", "تحويل بنكي", 1500.00, 0, 14900.00))


def _statement(path: Path, rows: tuple[tuple[object, ...], ...]) -> Path:
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "كشف"
    sheet.append(list(HEADER))
    for row in rows:
        sheet.append(list(row))
    book.save(path)
    return path


def _open(path: Path) -> tuple[object, object]:
    _app, window, _facts = build_window(["--file", str(path)])
    return _app, window


def test_a_bank_statement_file_opens_on_the_bank_analysis(tmp_path: Path) -> None:
    """الكشف بيتفتح على تاب كشف البنك، والتاب بيفضل في مكانه (DF-285)."""
    _app, window = _open(_statement(tmp_path / "كشف.xlsx", SOUND_ROWS))
    try:
        shell = window.shell
        assert "كشف بنك" in shell.kind_chip.text()
        assert window.tabs.tabText(window.tabs.currentIndex()) == "كشف البنك والمطابقة"
        assert window.tabs.tabText(0) == "الرئيسية"
        assert window.tabs.tabText(window.tabs.currentIndex()) == "كشف البنك والمطابقة"
        assert int(getattr(shell, "_bank_statement_lines", 0)) == 4
    finally:
        window.close()


def test_the_walk_comes_from_the_imported_table_and_says_the_chain_is_sound(
    tmp_path: Path,
) -> None:
    """التحليل من الجدول المستورد: 4 حركات، وداخل 6,500.00، والرصيد متتابع."""
    _app, window = _open(_statement(tmp_path / "كشف.xlsx", SOUND_ROWS))
    try:
        report = window.shell.bank.walk
        assert report is not None
        assert report.counted == 4
        assert round(report.total_in, 2) == 6500.00
        assert round(report.total_out, 2) == 2000.00
        assert round(report.opening, 2) == 10000.00
        assert round(report.closing, 2) == 14500.00
        assert report.breaks == ()
        assert "متتابع" in report.walk_sentence()
    finally:
        window.close()


def test_a_broken_balance_chain_is_caught_on_the_imported_table(tmp_path: Path) -> None:
    """الرصيد المكسور بيطلع بالرقم: التحليل مش عرض، ده فحص على الجدول."""
    _app, window = _open(_statement(tmp_path / "مكسور.xlsx", BROKEN_ROWS))
    try:
        report = window.shell.bank.walk
        assert report is not None
        assert len(report.breaks) == 1
        assert round(report.breaks[0].difference, 2) == 400.00
        assert "مكسور" in report.walk_sentence()
    finally:
        window.close()


def test_a_plain_table_does_not_get_the_bank_analysis(tmp_path: Path) -> None:
    """جدول مش كشف: مفيش تحليل كشف، والتاب اللي بيفتح مش تاب البنك."""
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.append(["ملاحظة", "قيمة"])
    sheet.append(["سطر أول", 1])
    path = tmp_path / "عادي.xlsx"
    book.save(path)
    _app, window = _open(path)
    try:
        assert window.tabs.tabText(window.tabs.currentIndex()) != "كشف البنك والمطابقة"
        assert int(getattr(window.shell, "_bank_statement_lines", 0)) == 0
        assert window.shell.bank.walk is None
    finally:
        window.close()
