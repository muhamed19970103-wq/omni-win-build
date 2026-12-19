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


def test_grouping_counts_rows_and_sums_the_numbers() -> None:
    """التجميع: عدد صفوف ومجموع كل عمود رقمي، على الأعمدة المختارة."""
    connection = _table()
    target = grouped_table(connection, "t", ["city"])
    rows = connection.execute(f"SELECT * FROM {target} ORDER BY city").fetchall()  # noqa: S608
    columns = [row[0] for row in connection.execute(f"DESCRIBE {target}").fetchall()]
    assert "عدد الصفوف" in columns
    assert any(name.startswith("مجموع") for name in columns)
    by_city = {row[0]: row for row in rows}
    assert by_city["القاهرة"][columns.index("عدد الصفوف")] == 2
    total_column = next(index for index, name in enumerate(columns) if name.startswith("مجموع"))
    assert by_city["القاهرة"][total_column] == pytest.approx(300.0)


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
