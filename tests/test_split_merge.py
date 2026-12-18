"""فصل/دمج: خطة قبل التنفيذ، وتراجع بيرجّع الأصل، والدمج ما بيلمسش الأصل."""

from __future__ import annotations

import duckdb
import pytest

from omni.analysis.split_merge import (
    SplitMergeError,
    apply_merge,
    apply_split,
    plan_merge,
    plan_split,
    restore_split,
)


def _invoices() -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE invoices AS SELECT * FROM (VALUES "
        "('A-1','صنف أ',100.0,'يناير'),('A-2','صنف ب',250.0,'فبراير'),"
        "('A-3','صنف ج',90.0,'يناير'),('A-4','صنف د',410.0,'مارس')"
        ") v(code, item, amount, month)"
    )
    return connection


def test_split_previews_then_moves_and_undo_puts_everything_back() -> None:
    connection = _invoices()
    plan = plan_split(connection, "invoices", "month", "يناير")
    # الخطة بتقول الأرقام قبل أي نقل.
    assert plan.rows_before == 4
    assert plan.moving == 2
    assert plan.rows_after == 2
    # وقبل التنفيذ مفيش حاجة اتغيّرت.
    assert connection.execute("SELECT count(*) FROM invoices").fetchone()[0] == 4

    backup = apply_split(connection, plan)
    assert connection.execute("SELECT count(*) FROM invoices").fetchone()[0] == 2
    moved = connection.execute(f'SELECT count(*) FROM "{plan.target}"').fetchone()  # noqa: S608
    assert moved is not None
    assert moved[0] == 2

    rows = restore_split(connection, "invoices", plan.target, backup)
    assert rows == 4
    # الضابط السالب: بعد التراجع مفيش جدول فصل سايب وراه، والأصل زي ما كان.
    assert connection.execute("SELECT count(*) FROM invoices").fetchone()[0] == 4
    assert (
        connection.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [plan.target]
        ).fetchone()[0]
        == 0
    )


def test_split_refuses_a_value_that_matches_nothing() -> None:
    connection = _invoices()
    with pytest.raises(SplitMergeError):
        plan_split(connection, "invoices", "month", "أبريل")
    with pytest.raises(SplitMergeError):
        plan_split(connection, "invoices", "no_such_column", "يناير")


def test_merge_counts_matches_and_misses_before_it_builds_anything() -> None:
    connection = _invoices()
    connection.execute(
        "CREATE TABLE months AS SELECT * FROM (VALUES "
        "('يناير','Q1'),('فبراير','Q1'),('مايو','Q2')) v(month, quarter)"
    )
    plan = plan_merge(connection, "invoices", "months", "month")
    assert plan.rows == 3  # يناير مرتين + فبراير مرة
    assert plan.left_only == 1  # مارس
    assert plan.right_only == 1  # مايو
    # مفيش جدول اتعمل في مرحلة الخطة.
    assert (
        connection.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [plan.target]
        ).fetchone()[0]
        == 0
    )

    target = apply_merge(connection, plan)
    merged = connection.execute(f'SELECT count(*) FROM "{target}"').fetchone()  # noqa: S608
    assert merged is not None
    assert merged[0] == 3
    # الأعمدة: كل أعمدة الشمال + الجديد من اليمين.
    columns = [row[0] for row in connection.execute(f'DESCRIBE "{target}"').fetchall()]
    assert columns == ["code", "item", "amount", "month", "quarter"]
    # الضابط السالب: الجدولين الأصليين زي ما هما.
    assert connection.execute("SELECT count(*) FROM invoices").fetchone()[0] == 4
    assert connection.execute("SELECT count(*) FROM months").fetchone()[0] == 3


def test_merge_with_a_left_join_keeps_every_left_row() -> None:
    connection = _invoices()
    connection.execute("CREATE TABLE months AS SELECT 'يناير' AS month, 'Q1' AS quarter")
    plan = plan_merge(connection, "invoices", "months", "month", how="left")
    target = apply_merge(connection, plan)
    merged = connection.execute(f'SELECT count(*) FROM "{target}"').fetchone()  # noqa: S608
    assert merged is not None
    assert merged[0] == 4
    missing = f'SELECT count(*) FROM "{target}" WHERE quarter IS NULL'  # noqa: S608
    empty = connection.execute(missing).fetchone()
    assert empty is not None
    assert empty[0] == 2
