"""كاشف الأخطاء: تنسيق، تكرار، وشواذ — في جدول نتائج واحد، والأصل ما بيتلمسش."""

from __future__ import annotations

import duckdb

from omni.analysis.error_finder import KIND_DUPLICATE, KIND_FORMAT, KIND_OUTLIER, find_errors


def _dirty() -> duckdb.DuckDBPyConnection:
    """جدول فيه صف مكرر، وقيمة شاذة، ورقم مخزّن كنص."""
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t (name VARCHAR, amount DOUBLE, note VARCHAR)")
    # عمود `note` فيه تاريخ بصيغة تانية جنب ISO: العمود مش متسق، وده عيب تنسيق.
    connection.execute(
        "INSERT INTO t VALUES ('أ', 100.0, '2026-03-12'), ('أ', 100.0, '2026-03-12'),"
        " ('ب', 120.0, '2026-04-01'), ('ج', 110.0, '2026-04-02'),"
        " ('د', 115.0, '2026-04-03'), ('هـ', 9000.0, '12/03/2026')"
    )
    return connection


def _kinds(connection: duckdb.DuckDBPyConnection, table: str) -> dict[str, int]:
    rows = connection.execute(
        f'SELECT "النوع", count(*) FROM "{table}" GROUP BY 1'  # noqa: S608
    ).fetchall()
    return {str(row[0]): int(row[1]) for row in rows}


def test_it_finds_duplicates_outliers_and_format_issues_in_one_table() -> None:
    """الأنواع التلاتة بتظهر في جدول واحد، وكل واحدة بعددها."""
    connection = _dirty()
    report = find_errors(connection, "t")
    kinds = _kinds(connection, report.table)
    assert kinds.get(KIND_DUPLICATE, 0) == 1, kinds
    assert kinds.get(KIND_OUTLIER, 0) >= 1, kinds
    assert kinds.get(KIND_FORMAT, 0) >= 1, kinds
    assert report.total == sum(kinds.values())
    assert report.rows == 6


def test_the_original_table_is_untouched() -> None:
    """الضابط السالب: الكشف قراية بس — الصفوف والقيم زي ما هي."""
    connection = _dirty()
    find_errors(connection, "t")
    assert connection.execute("SELECT count(*) FROM t").fetchone()[0] == 6
    values = [row[0] for row in connection.execute("SELECT amount FROM t").fetchall()]
    assert values == [100.0, 100.0, 120.0, 110.0, 115.0, 9000.0]


def test_a_clean_table_reports_nothing() -> None:
    """جدول نضيف: صفر ملاحظات، وجدول نتائج فاضي مش مفقود."""
    connection = duckdb.connect()
    connection.execute("CREATE TABLE clean (name VARCHAR, amount DOUBLE)")
    connection.execute("INSERT INTO clean VALUES ('أ', 1.0), ('ب', 2.0), ('ج', 3.0), ('د', 4.0)")
    report = find_errors(connection, "clean")
    assert report.total == 0
    assert connection.execute(f'SELECT count(*) FROM "{report.table}"').fetchone()[0] == 0  # noqa: S608
