"""فحص التنسيق: بيلاقي العيوب الحقيقية وسايب الجدول زي ما هو."""

from __future__ import annotations

import duckdb

from omni.analysis.format_check import check_format


def _table() -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE t AS SELECT * FROM (VALUES "
        "('100', ' أحمد ', '2026-01-05', 1),"
        "('250.5', 'منى', '05/01/2026', 2),"
        "('نص', 'سامي', '2026-01-07', 3)"
        ") v(amount, name, day, id)"
    )
    return connection


def test_it_finds_the_three_shape_problems_and_leaves_the_table_alone() -> None:
    connection = _table()
    report = check_format(connection, "t")
    kinds = {finding.kind for finding in report.findings}
    assert "numbers_as_text" in kinds
    assert "whitespace" in kinds
    assert "mixed_dates" in kinds
    # الأرقام اللي فعلا أرقام: 2 مش 3 (الثالث نص حقيقي).
    amounts = report.by_kind("numbers_as_text")
    assert len(amounts) == 1
    assert amounts[0].column == "amount"
    assert amounts[0].rows == 2
    assert report.rows == 3
    assert report.columns == 4
    # الضابط السالب: الجدول ما اتغيّرش.
    assert connection.execute("SELECT count(*) FROM t").fetchone()[0] == 3


def test_a_clean_table_says_it_is_clean() -> None:
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE clean AS SELECT * FROM (VALUES (1,'أحمد'),(2,'منى')) v(id, name)"
    )
    report = check_format(connection, "clean")
    assert report.clean
    assert report.findings == ()
    assert "مفيش عيوب تنسيق" in report.summary()


def test_a_table_with_no_columns_is_refused() -> None:
    connection = duckdb.connect()
    connection.execute("CREATE TABLE empty(id INTEGER)")
    report = check_format(connection, "empty")
    assert report.rows == 0
    assert report.clean
