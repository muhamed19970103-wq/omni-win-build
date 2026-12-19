"""البحث في كل الصفوف: نص واحد، كل الأعمدة، والأصل ما بيتلمسش."""

from __future__ import annotations

import duckdb
import pytest

from omni.analysis.find_rows import FindError, count_rows, search_table


def _table() -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t (name VARCHAR, note VARCHAR, amount DOUBLE)")
    connection.execute(
        "INSERT INTO t VALUES ('شركة أسيوط', 'فاتورة مارس', 100.0),"
        " ('شركة القاهرة', 'فاتورة أبريل', 200.0),"
        " ('مورد الجيزة', 'إيصال', 300.0),"
        " ('شركة أسوان', 'فاتورة مايو', 400.0),"
        " ('مخزن', 'مرتجع', 500.0)"
    )
    return connection


def test_a_word_finds_rows_in_any_column() -> None:
    """الكلمة بتلاقيها في عمود الاسم أو عمود الملاحظة، مش في الأول بس."""
    connection = _table()
    target = search_table(connection, "t", "فاتورة")
    assert count_rows(connection, target) == 3
    names = [row[0] for row in connection.execute(f"SELECT name FROM {target}").fetchall()]  # noqa: S608
    assert names == ["شركة أسيوط", "شركة القاهرة", "شركة أسوان"]


def test_the_search_ignores_letter_case_and_is_a_substring() -> None:
    """مش حساس لحالة الحرف، وبيطابق جزء من الكلمة."""
    connection = _table()
    target = search_table(connection, "t", "أسوان")
    assert count_rows(connection, target) == 1
    connection.execute("INSERT INTO t VALUES ('ACME', 'x', 1.0)")
    upper = search_table(connection, "t", "acme")
    assert count_rows(connection, upper) == 1


def test_a_quote_in_the_query_does_not_break_the_sql() -> None:
    """الضابط السالب: نص فيه علامة تنصيص بيتعامل كنص، مش كود."""
    connection = _table()
    target = search_table(connection, "t", "o'brien")
    assert count_rows(connection, target) == 0
    assert count_rows(connection, "t") == 5, "الجدول الأصلي اتغيّر"


def test_an_empty_query_is_refused_and_nothing_is_created() -> None:
    """نص فاضي بيترفض برسالة، ومفيش جدول ناتج."""
    connection = _table()
    with pytest.raises(FindError):
        search_table(connection, "t", "   ")
    tables = [
        row[0]
        for row in connection.execute("SELECT table_name FROM information_schema.tables").fetchall()
    ]
    assert "t__found" not in tables


def test_the_limit_caps_the_result() -> None:
    """النتيجة محدودة، والعدد الحقيقي بيتحسب من الجدول."""
    connection = duckdb.connect()
    connection.execute("CREATE TABLE big (text VARCHAR)")
    connection.execute("INSERT INTO big SELECT 'match ' || i FROM range(100) t(i)")
    target = search_table(connection, "big", "match", limit=10)
    assert count_rows(connection, target) == 10
    assert count_rows(connection, "big") == 100
