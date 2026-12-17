"""مسار «حمّل كشف»: كشف بنك حقيقي الصيغة، ومطابقته على الجدول المفتوح.

`omni.bank` كان بيقرا الكشوف ومفيش طريق من الشاشة. التستات بتقرا ملف MT940
مكتوب بنفس بنية ملفات البنوك، وبتطابقه على جدول، وبتدوس الزرار في التبويب.
"""

from __future__ import annotations

import os
from decimal import Decimal

import duckdb
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.engines.adapters import EngineError, status_cards
from omni.engines.bank_route import (
    MATCHED,
    STATEMENT_ONLY,
    TABLE_ONLY,
    read_statement_transactions,
    reconcile_statement,
)
from omni.ui.app import create_app
from omni.ui.grid import DuckTableModel
from omni.ui.shell.engines_panel import EnginesPanel, shown

STATEMENT = """{1:F01BANKEGCX0000000000}{2:O9401200261217BANKEGCX0000000000000000000012171200N}{4:
:20:OMNI-TEST-1
:25:123456789
:28C:1/1
:60F:C261201EGP10000,00
:61:2612021202C185000,00NTRFINV-1041
:86:دفعة مقاولة المرحلة الأولى
:61:2612091209D92000,00NTRFPO-2210
:86:توريد حديد تسليح
:61:2612161216C9999,00NTRFEXTRA-9
:86:حركة مش في الجدول
:62F:C261217EGP102999,00
-}"""


@pytest.fixture
def statement(tmp_path):
    """كشف MT940 مكتوب في ملف — زي اللي البوابة بتنزّله."""
    path = tmp_path / "statement.sta"
    path.write_text(STATEMENT, encoding="utf-8")
    return path


@pytest.fixture
def model() -> DuckTableModel:
    """جدول فيه حركتين من الكشف وحركة زيادة — عشان المطابقة تتقاس من الجهتين."""
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE src AS SELECT * FROM (VALUES "
        "('2026-12-02', 'دفعة مقاولة المرحلة الأولى', 185000.0, 'INV-1041'), "
        "('2026-12-09', 'توريد حديد تسليح', -92000.0, 'PO-2210'), "
        "('2026-12-14', 'شراء أسمنت', -64400.0, 'PO-2255')) AS t(التاريخ, البيان, المبلغ, المرجع)"
    )
    return DuckTableModel(connection, "src")


def test_the_statement_is_read_from_a_file(statement) -> None:
    """الملف بيتقرا ككشف MT940، والحركات بتطلع بإشارتها."""
    transactions = read_statement_transactions(statement)
    assert len(transactions) == 3
    assert transactions[0].reference == "INV-1041"


def test_a_file_that_is_not_a_statement_says_so(tmp_path) -> None:
    """ملف مش كشف: سبب بالعربي بيسمّي الصيغ المدعومة، مش استثناء خام."""
    path = tmp_path / "notes.txt"
    path.write_text("ده ملف ملاحظات عادي", encoding="utf-8")
    with pytest.raises(EngineError) as caught:
        read_statement_transactions(path)
    assert "MT940" in str(caught.value)


def test_reconcile_matches_both_sides_and_shows_the_leftovers(statement) -> None:
    """كل حركة بتتصنّف: مطابق · في الكشف بس · في الجدول بس."""
    transactions = read_statement_transactions(statement)
    rows = [
        ["2026-12-02", "دفعة مقاولة المرحلة الأولى", Decimal("185000.0"), "INV-1041"],
        ["2026-12-09", "توريد حديد تسليح", Decimal("-92000.0"), "PO-2210"],
        ["2026-12-14", "شراء أسمنت", Decimal("-64400.0"), "PO-2255"],
    ]
    result = reconcile_statement(rows, transactions)
    kinds = [row[0] for row in result.rows]
    assert kinds.count(MATCHED) == 2
    assert kinds.count(STATEMENT_ONLY) == 1
    assert kinds.count(TABLE_ONLY) == 1
    assert "3 حركة في الكشف · 2 مطابقة" in result.notes[0]


def test_the_panel_loads_a_statement_and_fills_the_table(statement, model: DuckTableModel) -> None:
    """زرار «حمّل كشف» بيمشي على نفس مسار الملف ويملا جدول النتيجة."""
    create_app([])
    panel = EnginesPanel(model, "light")
    result = panel.load_statement(str(statement))
    assert result is not None
    assert panel.table.rowCount() == len(result.rows) == 4
    assert "مطابقة" in panel.bank_notes.text()
    assert panel.export_button.isEnabled()


def test_bank_is_no_longer_a_status_card() -> None:
    """`bank` بقى شغال — مكانه مش كارت «مش موصول»."""
    assert "bank" not in {card.engine for card in status_cards()}
    assert {card.engine for card in status_cards()} == {"batch", "service", "notebook"}


def test_numbers_are_shown_with_two_decimals_and_exported_exact() -> None:
    """العرض خانتين، والتصدير بيحتفظ بالدقة اللي المحرك طلعها."""
    assert shown(Decimal("62012.5000")) == "62,012.50"
    assert shown(Decimal("8")) == "8"
    assert shown("نص") == "نص"
