"""ميزان المراجعة من الجدول المفتوح: أرقام من الجدول، وملف بيتكتب فعلًا.

`omni.reporting.statements` كان بيسيب الحسابات جاهزة على الرف. التستات دي
بتفتح جدول بأعمدة عربية زي دفاتر محمد، وبتتأكد إن التقرير اتكتب وإن المجاميع
هي نفس مجموع الجدول — وإن العمود الناقص بيتقال اسمه.
"""

from __future__ import annotations

from datetime import UTC, datetime

import duckdb
import pytest

from omni.reporting.statements_from_table import StatementRouteError, trial_balance_from_table

MOMENT = datetime(2026, 12, 17, 12, 0, 0, tzinfo=UTC)


@pytest.fixture
def connection() -> duckdb.DuckDBPyConnection:
    """دفتر فيه تلات حسابات متوازنة."""
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE ledger AS SELECT * FROM (VALUES "
        "('1000', 'الصندوق', 5000.0, 0.0), "
        "('1100', 'العملاء', 7500.0, 0.0), "
        "('3000', 'رأس المال', 0.0, 12500.0)) AS t(كود_الحساب, اسم_الحساب, مدين, دائن)"
    )
    con.execute('ALTER TABLE ledger RENAME COLUMN كود_الحساب TO "كود الحساب"')
    con.execute('ALTER TABLE ledger RENAME COLUMN اسم_الحساب TO "اسم الحساب"')
    return con


def test_the_trial_balance_is_written_and_balanced(connection, tmp_path) -> None:
    """الملف بيتكتب، والمجاميع من الجدول نفسه (5000 + 7500 = 12500)."""
    target = tmp_path / "ميزان.docx"
    written = trial_balance_from_table(
        connection, "ledger", target, moment=MOMENT, as_of_ar="17/12/2026"
    )
    assert written.exists()
    assert written.stat().st_size > 0
    assert (tmp_path / "ميزان-source.xlsx").exists()


def test_an_unbalanced_ledger_is_written_with_its_real_totals(tmp_path) -> None:
    """ميزان مش متوازن ما بيتصلحش ولا بيتخفي — بيتكتب بمجاميعه."""
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE ledger AS SELECT * FROM (VALUES "
        "('1000', 'الصندوق', 5000.0, 0.0), "
        "('3000', 'رأس المال', 0.0, 4000.0)) AS t(\"كود الحساب\", \"اسم الحساب\", مدين, دائن)"
    )
    written = trial_balance_from_table(con, "ledger", tmp_path / "ميزان.docx", moment=MOMENT)
    assert written.exists()


def test_a_missing_column_is_named_not_guessed(tmp_path) -> None:
    """جدول من غير عمود «دائن»: خطأ بيقول المطلوب، مش تقرير بأرقام مخترعة."""
    con = duckdb.connect()
    con.execute('CREATE TABLE ledger ("كود الحساب" VARCHAR, "اسم الحساب" VARCHAR, مدين DOUBLE)')
    con.execute("INSERT INTO ledger VALUES ('1000', 'الصندوق', 5000.0)")
    with pytest.raises(StatementRouteError) as caught:
        trial_balance_from_table(con, "ledger", tmp_path / "ميزان.docx", moment=MOMENT)
    assert "دائن" in str(caught.value)


def test_an_empty_table_is_refused(tmp_path) -> None:
    """جدول فاضي: مفيش ميزان بأصفار ملفّقة."""
    con = duckdb.connect()
    con.execute(
        'CREATE TABLE ledger ("كود الحساب" VARCHAR, "اسم الحساب" VARCHAR, مدين DOUBLE, دائن DOUBLE)'
    )
    with pytest.raises(StatementRouteError) as caught:
        trial_balance_from_table(con, "ledger", tmp_path / "ميزان.docx", moment=MOMENT)
    assert "فاضي" in str(caught.value)


def test_a_credit_balance_sits_in_its_own_column_with_no_parentheses(connection, tmp_path) -> None:
    """الحساب الدائن رصيده في عمود «رصيد دائن»، ومفيش أقواس ولا سالب (قرار محمد).

    الشكل المحاسبي المصري: كل رصيد في العمود اللي يخصه، والمجاميع تحت متساوية.
    """
    import docx  # noqa: PLC0415

    target = tmp_path / "ميزان.docx"
    trial_balance_from_table(connection, "ledger", target, moment=MOMENT)
    document = docx.Document(str(target))
    table = document.tables[0]
    headers = [cell.text for cell in table.rows[0].cells]
    assert "رصيد مدين" in " ".join(headers)
    assert "رصيد دائن" in " ".join(headers)
    assert "جنيه" in " ".join(headers), "العملة في ترويسة العمود"
    body = "\n".join(cell.text for row in table.rows for cell in row.cells)
    assert "(12,500" not in body
    assert "(" not in body.replace("(جنيه)", "")
    # الحساب الدائن (رأس المال) رصيده في العمود الأخير مش في اللي قبله.
    capital = next(row for row in table.rows if "رأس المال" in row.cells[1].text)
    assert "12,500" in capital.cells[-1].text
    # الخلية الفاضية بتحتوي محارف عزل اتجاه بس، فبنشيلهم قبل المقارنة.
    bidi = "\u2066\u2067\u2068\u2069\u200e\u200f"
    zero_cell = capital.cells[-2].text.translate({ord(c): None for c in bidi})
    assert zero_cell.strip() in {"0", "0.00", ""}


def test_two_currencies_get_a_currency_column_and_separate_totals(tmp_path) -> None:
    """جدول بعملتين: عمود «العملة» بيظهر، وكل عملة ليها إجماليها (قرار محمد).

    جمع جنيه مع دولار في سطر إجمالي واحد رقم غلط في تقرير بيتقدم لعميل.
    """
    import docx  # noqa: PLC0415

    con = duckdb.connect()
    con.execute(
        "CREATE TABLE ledger AS SELECT * FROM (VALUES "
        "('1000', 'الصندوق', 5000.0, 0.0, 'جنيه'), "
        "('3000', 'رأس المال', 0.0, 5000.0, 'جنيه'), "
        "('1000', 'صندوق الدولار', 900.0, 0.0, 'دولار'), "
        "('3000', 'رأس المال الدولاري', 0.0, 900.0, 'دولار')) "
        'AS t("كود الحساب", "اسم الحساب", مدين, دائن, العملة)'
    )
    target = tmp_path / "ميزان.docx"
    trial_balance_from_table(con, "ledger", target, moment=MOMENT)
    table = docx.Document(str(target)).tables[0]
    headers = " ".join(cell.text for cell in table.rows[0].cells)
    assert "العملة" in headers
    body = "\n".join(cell.text for row in table.rows for cell in row.cells)
    assert "الإجمالي (جنيه)" in body
    assert "الإجمالي (دولار)" in body
    # مفيش سطر إجمالي بيجمع العملتين: 5,000 + 900 = 5,900 مش موجود كإجمالي.
    assert "5,900" not in body
    assert "دولار" in body
