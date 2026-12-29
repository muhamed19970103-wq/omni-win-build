"""حارس: كل خلية مبلغ على أي شاشة بتتكتب بنفس الصيغة `1,234.56`.

العيب اللي الحارس ده بيمنعه: خلية مبلغ طلعت `7500.00` وسط صفوف `18,000.00`،
فالقارئ مش عارف الرقم ده 7500 ولا 7,500 ولا حاجة تانية. الصيغة في البرنامج
واحدة (`omni.format.numbers`)، والحارس بيتأكد إنها وصلت للشاشة فعلًا: بيقرا
النص اللي هيترسم في الخلية، مش القيمة اللي في الموديل.

الضابط السالب: خلية مبلغ بنص خام (`7500.00`) لازم تتفشل — من غير الضابط ده
الحارس ممكن يكون بيدوّر على حاجة مش موجودة ويفضل أخضر على طول.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from omni.branding.money import is_money
from omni.ui.components.data_table import Column, DataTable

#: الشكل الوحيد المسموح لخلية مبلغ: فاصلة آلاف، نقطة عشرية، خانتين.
#: علامة اتجاه الكتابة (`\u200e`) قبل السالب جزء من القاعدة في RTL، مش خروج عنها.
MONEY_PATTERN = re.compile("^\u200e?-?\\d{1,3}(,\\d{3})*\\.\\d{2}$")

#: ملفات العيّنة: موجودة على المكنة اللي بتشغّل التستات دي.
#: عيّنات متتبَّعة في الشجرة — صغيرة ومولّدة، ومش بيانات عميل.
DATA = Path(__file__).resolve().parent / "data"
EXPENSES_SAMPLE = DATA / "expenses-2026.csv"
BALANCE_SAMPLE = DATA / "odoo-trial-balance.csv"


def _is_money_column(table: DataTable, position: int) -> bool:
    """العمود بيحمل مبلغ؟ إما معلّم كده، أو عنوانه بيقول، أو قيمه Decimal.

    عمود «المبلغ» في تاب التحليل بييجي من نوع العمود في الملف (number) مش من
    قائمة كلمات، فالحارس بيسأل القيم نفسها كمان: Decimal من الاستيراد = مبلغ.
    """
    column = table.columns[position]
    if column.money or is_money(column.title):
        return True
    if column.kind != "number":
        return False
    model = table.model
    for row in range(model.rowCount()):
        value = model.data(model.index(row, position), Qt.ItemDataRole.DisplayRole)
        text = "" if value is None else str(value)
        if text:
            return MONEY_PATTERN.match(text) is not None
    return False


def money_cells(table: DataTable) -> list[tuple[str, int, str]]:
    """كل خلية مبلغ على الجدول: (اسم العمود، رقم الصف، النص المرسوم)."""
    model = table.model
    found: list[tuple[str, int, str]] = []
    for position, column in enumerate(table.columns):
        if not _is_money_column(table, position):
            continue
        for row in range(model.rowCount()):
            text = model.data(model.index(row, position), Qt.ItemDataRole.DisplayRole)
            found.append((column.title, row, "" if text is None else str(text)))
    return found


def violations(cells: list[tuple[str, int, str]]) -> list[str]:
    """الخلايا اللي خرجت عن الصيغة، بنصها ومكانها."""
    return [
        f"{column} row {row}: {text!r}"
        for column, row, text in cells
        if text and not MONEY_PATTERN.match(text)
    ]


@pytest.fixture(scope="module")
def app() -> QApplication:
    """A QApplication for the offscreen widget tests."""
    existing = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing
    return QApplication([])


def _expenses_table(app: QApplication) -> DataTable:  # noqa: ARG001 - the app must exist
    """جدول التحليل على ملف مصاريف حقيقي: الأرقام بتيجي Decimal من الاستيراد."""
    from omni.desktop import build_window  # noqa: PLC0415 - استيراد وقت الحاجة

    assert EXPENSES_SAMPLE.is_file(), f"العيّنة المتتبَّعة مش موجودة: {EXPENSES_SAMPLE}"
    _app, window, _facts = build_window(["--file", str(EXPENSES_SAMPLE)])
    shell = window.shell
    shell.show_tab(shell.analysis)
    for _ in range(6):
        QApplication.processEvents()
    return shell.analysis._table


def _window_tables(source: Path) -> list[DataTable]:
    """كل جداول النافذة بعد فتح ملف: كل شاشة، مش شاشة واحدة."""
    from omni.desktop import build_window  # noqa: PLC0415 - استيراد وقت الحاجة

    _app, window, _facts = build_window(["--file", str(source)])
    shell = window.shell
    for widget in (shell.analysis, shell.month_end, shell.bank, shell.tax):
        # شاشة مش موجودة في النسخة دي بتتخطّى: الحارس بيمشي على اللي موجود.
        if widget is not None:
            shell.show_tab(widget)
        for _ in range(3):
            QApplication.processEvents()
    return list(window.findChildren(DataTable))


def test_every_money_cell_in_the_analysis_table_has_one_format(app: QApplication) -> None:
    """تحليل المصاريف: كل خلية مبلغ بنفس الصيغة، بأسمائها لو خرجت."""
    table = _expenses_table(app)
    cells = money_cells(table)
    assert cells, "the analysis table has no money column, so the check proves nothing"
    assert violations(cells) == []


def test_a_raw_number_in_a_money_column_is_caught(app: QApplication) -> None:  # noqa: ARG001 - التطبيق لازم يتعمل الأول
    """الضابط السالب: نص خام زي «7500.00» لازم يتفشل."""
    table = DataTable(
        columns=[Column("المبلغ", "المبلغ", kind="text", align="end", money=True)],
        rows=[{"المبلغ": "7500.00"}],
        mode="light",
    )
    cells = money_cells(table)
    assert cells, "the guard found no cells, so it proves nothing"
    assert violations(cells), "a raw 7500.00 passed the guard"


def test_every_money_cell_in_every_screen_has_one_format(app: QApplication) -> None:  # noqa: ARG001
    """كل جدول في كل شاشة على ملف مصاريف حقيقي: مفيش خلية مبلغ خارج الصيغة."""
    assert EXPENSES_SAMPLE.is_file(), f"العيّنة المتتبَّعة مش موجودة: {EXPENSES_SAMPLE}"
    tables = _window_tables(EXPENSES_SAMPLE)
    assert tables, "no tables were found, so the check proves nothing"
    checked = 0
    for table in tables:
        cells = money_cells(table)
        checked += len(cells)
        assert violations(cells) == [], f"table {table.objectName()}"
    assert checked > 0, "no money cells were found on any screen"


def test_the_balance_card_money_cells_have_one_format(app: QApplication) -> None:  # noqa: ARG001 - التطبيق لازم يتعمل الأول
    """بطاقة ميزان المراجعة: نفس الحارس على جدول تاني."""
    from omni.desktop import build_window  # noqa: PLC0415 - استيراد وقت الحاجة

    assert BALANCE_SAMPLE.is_file(), f"العيّنة المتتبَّعة مش موجودة: {BALANCE_SAMPLE}"
    _app, window, _facts = build_window(["--file", str(BALANCE_SAMPLE)])
    shell = window.shell
    shell.show_tab(shell.month_end)
    for _ in range(6):
        QApplication.processEvents()
    cells = money_cells(shell.month_end._balance_table)
    assert cells, "the balance table has no money column, so the check proves nothing"
    assert violations(cells) == []
