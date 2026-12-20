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
from omni.ui.shell.split_merge_dialog import MergeDialog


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


def test_the_dialogs_preview_then_run_and_the_result_table_is_ready() -> None:
    """الحوارات: خطة بالأرقام الأول، بعدها تنفيذ، والنتيجة جدول جديد."""
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.shell.split_merge_dialog import MergeDialog, SplitDialog  # noqa: PLC0415

    create_app([])
    connection = _invoices()
    dialog = SplitDialog(connection, "invoices", ["code", "item", "amount", "month"])
    dialog.column.setCurrentText("month")
    dialog.value.setText("يناير")
    plan = dialog.preview()
    assert plan is not None
    assert plan.moving == 2
    # قبل التنفيذ مفيش حاجة اتغيّرت ولا زرار التنفيذ اشتغل لوحده.
    assert connection.execute("SELECT count(*) FROM invoices").fetchone()[0] == 4
    target = dialog.confirm()
    assert target is not None
    assert connection.execute("SELECT count(*) FROM invoices").fetchone()[0] == 2
    rows = dialog.undo()
    assert rows == 4
    assert connection.execute("SELECT count(*) FROM invoices").fetchone()[0] == 4

    connection.execute("CREATE TABLE months AS SELECT 'يناير' AS month, 'Q1' AS quarter")
    merge = MergeDialog(connection, "invoices", ["months"], ["code", "item", "amount", "month"])
    merge.table.setCurrentText("months")
    merge.key.setCurrentText("month")
    merged = merge.confirm()
    assert merged is not None
    counted = connection.execute(f'SELECT count(*) FROM "{merged}"').fetchone()  # noqa: S608
    assert counted is not None
    assert counted[0] == 2
    # الأصل ما اتغيّرش بالدمج.
    assert connection.execute("SELECT count(*) FROM invoices").fetchone()[0] == 4


def test_the_ribbon_carries_split_and_merge_and_the_result_opens_in_the_grid() -> None:
    """الزراير في الشريط، والنتيجة بتفتح في نفس مساحة الشغل."""
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    connection = _invoices()
    window = MainWindow(
        DuckTableModel(connection, "invoices"), dataset_label="demo", with_shell=True
    )
    shell = window.shell
    assert shell is not None
    keys = set(shell.ribbon.buttons())
    assert {"split", "merge"} <= keys

    connection.execute("CREATE TABLE copy AS SELECT * FROM invoices WHERE month = 'يناير'")
    rows = shell.show_table("copy")
    assert rows == 2
    # الشبكة بقت بتقرا الجدول الناتج، والأصل زي ما هو.
    assert window.grid.model().source == "copy"
    assert connection.execute("SELECT count(*) FROM invoices").fetchone()[0] == 4


def test_the_merge_dialog_shows_the_name_the_user_knows() -> None:
    """القايمة بتعرض اسم الملف، والجدول الداخلي بيتحفظ في بيانات العنصر.

    كانت بتعرض `src_2` و`__omni_work__…` — أسماء مالهاش معنى للمستخدم
    (2026-12-20).
    """
    connection = duckdb.connect()
    connection.execute("CREATE TABLE src AS SELECT 1 AS id, 10 AS amount")
    connection.execute("CREATE TABLE src_2 AS SELECT 1 AS id, 20 AS total")
    dialog = MergeDialog(
        connection,
        "src",
        ["src_2"],
        ["id", "amount"],
        None,
        labels={"src_2": "ميزان 2025.xlsx"},
    )
    assert dialog.table.currentText() == "ميزان 2025.xlsx"
    assert dialog.table.currentData() == "src_2"
    assert dialog._right_table() == "src_2"
    dialog.close()
