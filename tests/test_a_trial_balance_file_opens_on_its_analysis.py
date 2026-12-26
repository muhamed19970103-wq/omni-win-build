"""ملف ميزان المراجعة بيفتح على تحليل الميزان، مش على شبكة عامة.

طلب محمد (فويس ١٩ ديسمبر، عبر الأب): «ميزان المراجعة / كشف البنك كنوع ملف —
تحليل حقيقي على الجدول المستورد مش تابات عامة». التصنيف كان بيعرف الملف صح
(الشيب بيقول «ميزان مراجعة») لكن التاب اللي بيفتح كان «التصميم»، وبطاقة
الميزان مستخبية في «قفل الشهر» في آخر الشريط.

القاعدة اللي التست بيحرسها: نوع المستند بيغيّر **التاب اللي بيفتح** وترتيبه،
والتحليل بيتحسب من الجدول المستورد نفسه، ومفيش تاب بيتشال.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import openpyxl

from omni.desktop import build_window

TRIAL_BALANCE_ROWS = (
    ("رقم الحساب", "اسم الحساب", "مدين", "دائن", "الرصيد"),
    ("1001", "النقدية بالصندوق", 125000.00, 0.00, 125000.00),
    ("1002", "البنك الأهلي", 300000.00, 0.00, 300000.00),
    ("2001", "الموردون", 0.00, 180000.00, -180000.00),
    ("3001", "رأس المال", 0.00, 245000.00, -245000.00),
    ("", "الإجمالي", 425000.00, 425000.00, 0.00),
)


def _write_workbook(path: Path, rows: tuple[tuple[object, ...], ...]) -> None:
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "ورقة"
    for row in rows:
        sheet.append(list(row))
    book.save(path)


def _window(path: Path) -> tuple[object, object, object]:
    return build_window(["--file", str(path)])


def test_a_trial_balance_file_opens_on_the_balance_analysis(tmp_path: Path) -> None:
    """الميزان: الشيب بيقول النوع، والتاب اللي بيفتح هو تحليل الميزان."""
    path = tmp_path / "ميزان.xlsx"
    _write_workbook(path, TRIAL_BALANCE_ROWS)
    _app, window, _facts = _window(path)
    try:
        shell = window.shell
        assert "ميزان مراجعة" in shell.kind_chip.text()
        assert window.tabs.tabText(window.tabs.currentIndex()) == "قفل الشهر"
        # DF-285: التاب بيتفتح في مكانه، ومفيش تاب بيتنقل لأول الشريط.
        assert window.tabs.tabText(0) == "الرئيسية"
        assert "قفل الشهر" in [window.tabs.tabText(i) for i in range(window.tabs.count())]
        assert window.tabs.count() == 17
    finally:
        window.close()


def test_the_balance_card_shows_the_numbers_of_the_imported_table(tmp_path: Path) -> None:
    """البطاقة بتحسب من الجدول المستورد: مدين = دائن = 425,000.00."""
    path = tmp_path / "ميزان.xlsx"
    _write_workbook(path, TRIAL_BALANCE_ROWS)
    app, window, _facts = _window(path)
    try:
        # الميزان بيتحسب على خيط عامل (٢٠٠ ألف صف مش هتقف الشاشة عشانه)،
        # فالتست بيستنى النتيجة بدل ما يقراها في نفس اللحظة.
        deadline = time.monotonic() + 30
        report = None
        while time.monotonic() < deadline:
            app.processEvents()
            report = getattr(window.shell.month_end, "_balance", None)
            if report is not None:
                break
            time.sleep(0.05)
        assert report is not None, "بطاقة الميزان ما اتحسبتش من الجدول المفتوح"
        assert report.balance is not None
        assert float(report.balance.debit_total) == 425000.00
        assert float(report.balance.credit_total) == 425000.00
        assert report.balance.balanced is True
        assert len(report.lines) == 4
    finally:
        window.close()


def test_a_file_that_is_not_a_trial_balance_keeps_the_plain_tab(tmp_path: Path) -> None:
    """ملف مش ميزان: التاب اللي بيفتح زي ما هو — التصنيف مش بيقلب الشاشة."""
    path = tmp_path / "عادي.xlsx"
    _write_workbook(
        path,
        (("ملاحظة", "قيمة"), ("سطر أول", 1), ("سطر تاني", 2)),
    )
    _app, window, _facts = _window(path)
    try:
        assert window.tabs.tabText(window.tabs.currentIndex()) != "قفل الشهر"
        assert "ميزان مراجعة" not in window.shell.kind_chip.text()
    finally:
        window.close()
