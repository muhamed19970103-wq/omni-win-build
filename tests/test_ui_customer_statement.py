"""كشف حساب عميل: حركات الجدول المفتوح بأرصدتها التراكمية على الشاشة.

كشف الحساب كان بيطلع ملف على القرص وبس، والرصيد الافتتاحي صفر دايمًا. الاختبار
بيمشي من الحوار نفسه: يفتحه على جدول مولّد، يعرض الكشف، ويتأكد إن الرصيد
التراكمي صح، وإن الصف اللي رصيده المطبوع يخالف المحسوب بيتعلَّم ومابيتصدّرش
كأنه سليم.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import openpyxl
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import create_app
from omni.ui.shell.customer_statement_dialog import (
    CustomerStatementDialog,
    read_statement_rows,
)


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


COLUMNS = ["التاريخ", "البيان", "مدين", "دائن", "الرصيد"]
ROWS = [
    ("2026-09-01", "فاتورة ١", "100.00", "", "1100.00"),
    ("2026-09-05", "تحصيل", "", "250.00", "850.00"),
    ("2026-09-10", "فاتورة ٢", "300.00", "", "1150.00"),
]


def test_the_running_balance_starts_from_the_opening_and_moves_with_each_row() -> None:
    """الرصيد = اللي قبله + مدين − دائن، وأول حركة = الافتتاحي + حركتها."""
    statement = read_statement_rows(
        COLUMNS,
        list(ROWS),
        date_column="التاريخ",
        debit_column="مدين",
        credit_column="دائن",
        balance_column="الرصيد",
        description_column="البيان",
        opening="1000",
    )

    assert [row["balance"] for row in statement["rows"]] == [
        "1,100.00",
        "850.00",
        "1,150.00",
    ]
    assert statement["opening"] == "1,000.00"
    assert statement["closing"] == "1,150.00"
    assert statement["mismatches"] == 0
    assert statement["first"] == "2026-09-01"
    assert statement["last"] == "2026-09-10"


def test_a_printed_balance_that_disagrees_is_flagged_not_hidden() -> None:
    """سطر رصيده المطبوع غلط بيتعلَّم، وعدد المخالفات بيتقال."""
    broken = list(ROWS)
    broken[1] = ("2026-09-05", "تحصيل", "", "250.00", "9999.00")

    statement = read_statement_rows(
        COLUMNS,
        broken,
        date_column="التاريخ",
        debit_column="مدين",
        credit_column="دائن",
        balance_column="الرصيد",
        description_column="البيان",
        opening="1000",
    )

    assert statement["mismatches"] == 1
    flagged = [row for row in statement["rows"] if not row["_matches"]]
    assert len(flagged) == 1
    assert flagged[0]["balance"] == "850.00"
    assert flagged[0]["printed"] == "9,999.00"


def test_the_dialog_shows_the_statement_and_exports_it(tmp_path: Path) -> None:
    """الحوار بيعرض الجدول على الشاشة، والتصدير بيكتب نفس الأرقام."""
    connection = duckdb.connect()
    connection.execute(
        'CREATE TABLE "src" ("التاريخ" VARCHAR, "البيان" VARCHAR, "مدين" VARCHAR, '
        '"دائن" VARCHAR, "الرصيد" VARCHAR)'
    )
    connection.executemany('INSERT INTO "src" VALUES (?, ?, ?, ?, ?)', ROWS)

    dialog = CustomerStatementDialog(connection, "src", COLUMNS)
    dialog.opening.edit.setText("1000")
    dialog.build_statement()

    rows = dialog.result_table
    assert len(rows) == 3
    assert rows[-1]["balance"] == "1,150.00"
    assert dialog.export_button.isEnabled()

    target = dialog.export(tmp_path / "statement.xlsx")
    sheet = openpyxl.load_workbook(target).active
    values = list(sheet.iter_rows(values_only=True))
    assert values[0][0] == "رصيد افتتاحي"
    assert values[0][4] == "1,000.00"
    assert values[1][0] == "التاريخ"
    assert values[2][4] == "1,100.00"
    assert values[-1][0] == "رصيد ختامي"
    assert values[-1][4] == "1,150.00"


def test_a_missing_amount_column_says_which_column_instead_of_guessing() -> None:
    """عمود مش موجود = رسالة بتسمّيه، مش كشف على أرقام مخترعة."""
    connection = duckdb.connect()
    connection.execute('CREATE TABLE "src" ("التاريخ" VARCHAR, "مدين" VARCHAR)')
    connection.execute("INSERT INTO \"src\" VALUES ('2026-09-01', '100')")

    dialog = CustomerStatementDialog(connection, "src", ["التاريخ", "مدين"])
    result = dialog.build_statement()

    assert result is None
    assert dialog.result_table == []
    assert not dialog.export_button.isEnabled()
    assert "دائن" in dialog.summary.text()
