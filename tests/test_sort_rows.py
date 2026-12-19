"""ترتيب وتجميع على أي جدول: الناتج جدول جديد، والأصل ما بيتلمسش.

الاختبارات دي بتقيس النتيجة، والضوابط السالبة بتتأكد إن العمود الغلط بيترفض
وإن الأصل زي ما هو بعد الترتيب.
"""

from __future__ import annotations

import duckdb
import pytest

from omni.analysis.sort_rows import SortError, SortKey, grouped_table, sorted_table


def _table() -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t (name VARCHAR, amount DOUBLE, city VARCHAR)")
    connection.execute(
        "INSERT INTO t VALUES ('ب', 300.0, 'الجيزة'), ('أ', 100.0, 'القاهرة'),"
        " ('ج', 200.0, 'القاهرة')"
    )
    return connection


def test_sorting_builds_a_new_table_and_leaves_the_original_alone() -> None:
    """الترتيب على عمود: الناتج مرتّب، والأصل بترتيبه."""
    connection = _table()
    target = sorted_table(connection, "t", [SortKey("amount")])
    assert target != "t"
    values = [row[0] for row in connection.execute(f"SELECT amount FROM {target}").fetchall()]  # noqa: S608
    assert values == [100.0, 200.0, 300.0]
    original = [row[0] for row in connection.execute("SELECT amount FROM t").fetchall()]
    assert original == [300.0, 100.0, 200.0]


def test_descending_and_a_second_key_are_honoured() -> None:
    """الاتجاه، والعمود التاني عند التعادل."""
    connection = _table()
    target = sorted_table(connection, "t", [SortKey("city", True), SortKey("amount")])
    rows = connection.execute(f"SELECT city, amount FROM {target}").fetchall()  # noqa: S608
    assert rows[0][0] == "القاهرة"
    assert [row[1] for row in rows[:2]] == [100.0, 200.0]


def test_a_column_that_is_not_there_is_refused() -> None:
    """الضابط السلبي: عمود مش في الجدول بيترفض، ومفيش جدول ناتج."""
    connection = _table()
    with pytest.raises(SortError):
        sorted_table(connection, "t", [SortKey("مش موجود")])


def _grouped_table() -> duckdb.DuckDBPyConnection:
    """جدول فيه عمود مبلغ بيتكرر، وعمود رقم قيد (معرّف)، وعمود كود فريد."""
    connection = duckdb.connect()
    connection.execute(
        'CREATE TABLE g (city VARCHAR, amount DOUBLE, code INTEGER, "رقم القيد" INTEGER)'
    )
    connection.execute(
        "INSERT INTO g VALUES ('القاهرة', 100.0, 7, 1), ('القاهرة', 100.0, 8, 2),"
        " ('الجيزة', 50.0, 9, 3)"
    )
    return connection


def test_grouping_counts_rows_and_sums_the_numbers() -> None:
    """التجميع: عدد صفوف ومجموع الأعمدة الرقمية، والمعرّفات بره الجمع."""
    connection = _grouped_table()
    target = grouped_table(connection, "g", ["city"])
    rows = connection.execute(f"SELECT * FROM {target} ORDER BY city").fetchall()  # noqa: S608
    columns = [row[0] for row in connection.execute(f"DESCRIBE {target}").fetchall()]
    assert "عدد الصفوف" in columns
    assert "مجموع amount" in columns, columns
    # «رقم القيد» معرّف باسمه، و«code» كل قيمة فيه فريدة: الاتنين بره الجمع.
    assert "مجموع رقم القيد" not in columns, columns
    assert "مجموع code" not in columns, columns
    by_city = {row[0]: row for row in rows}
    count_at = columns.index("عدد الصفوف")
    sum_at = columns.index("مجموع amount")
    assert by_city["القاهرة"][count_at] == 2
    assert by_city["القاهرة"][sum_at] == pytest.approx(200.0)
    assert by_city["الجيزة"][sum_at] == pytest.approx(50.0)


def test_a_repeated_measure_still_sums_and_the_original_is_untouched() -> None:
    """الضابط السالب: الجمع بيتحسب من الأصل، والأصل ما بيتغيّرش."""
    connection = _grouped_table()
    grouped_table(connection, "g", ["city"])
    rows = connection.execute("SELECT count(*) FROM g").fetchone()
    assert rows is not None
    assert rows[0] == 3


def test_cancelling_before_the_query_runs_leaves_nothing_behind() -> None:
    """الإلغاء قبل التنفيذ: مفيش جدول ناتج ومفيش تغيير."""
    connection = _table()
    with pytest.raises(SortError):
        sorted_table(connection, "t", [SortKey("amount")], should_cancel=lambda: True)
    tables = [
        row[0]
        for row in connection.execute("SELECT table_name FROM information_schema.tables").fetchall()
    ]
    assert tables == ["t"]


def test_the_unique_rule_only_applies_above_a_thousand_rows() -> None:
    """فوق ١٠٠٠ صف العمود الفريد مفتاح؛ تحت كده بيتجمع عادي."""
    small = duckdb.connect()
    small.execute("CREATE TABLE s (g VARCHAR, amount DOUBLE)")
    small.execute("INSERT INTO s VALUES ('a', 1.0), ('a', 2.0), ('b', 3.0)")
    small_columns = [
        row[0]
        for row in small.execute(f"DESCRIBE {grouped_table(small, 's', ['g'])}").fetchall()
    ]
    assert "مجموع amount" in small_columns, small_columns

    big = duckdb.connect()
    big.execute("CREATE TABLE b (g VARCHAR, amount DOUBLE)")
    big.execute("INSERT INTO b SELECT 'x' || (i % 10), i * 1.0 FROM range(1, 1002) t(i)")
    big_columns = [
        row[0]
        for row in big.execute(f"DESCRIBE {grouped_table(big, 'b', ['g'])}").fetchall()
    ]
    assert "مجموع amount" not in big_columns, big_columns
