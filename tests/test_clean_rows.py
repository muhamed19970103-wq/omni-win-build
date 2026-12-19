"""تنضيف الجدول: معاينة، تنفيذ، وتراجع — والضابط السالب: جدول نضيف مايتغيّرش.

«نظّف» كان بيمسح الفلاتر بس. الاختبارات دي بتحرس التنضيف الحقيقي: الأرقام
المخزّنة نص بتتحوّل رقم، المسافات بتتقص، الصفوف والأعمدة الفاضية بتتشال،
والتراجع بيرجّع الجدول بأعمدته — مش صفوفه بس.
"""

from __future__ import annotations

import duckdb
import pytest

from omni.analysis.clean_rows import CleanError, apply_clean, plan_clean, restore


def _dirty() -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect()
    connection.execute(
        """
        CREATE TABLE t (
            name VARCHAR, city VARCHAR, amount VARCHAR, note VARCHAR
        )
        """
    )
    connection.execute(
        "INSERT INTO t VALUES "
        "('  أحمد ', ' القاهرة ', '1,200.50', NULL),"
        "('منى', 'الجيزة', '300', NULL),"
        "('   ', '   ', '', NULL)"
    )
    return connection


def test_the_plan_counts_what_will_change_without_touching_the_data() -> None:
    """الخطة بتعدّ التغييرات، والبيانات زي ما هي."""
    connection = _dirty()
    plan = plan_clean(connection, "t")
    assert plan.rows_before == 3
    assert plan.trim_cells >= 4
    # الأرقام بقت `__rid` (يبدأ من ١) بدل `rowid` (يبدأ من ٠): نفس الصف الثالث.
    assert plan.empty_rows == (3,)
    assert plan.empty_columns == ("note",)
    assert "amount" in plan.number_columns
    assert plan.rows_after == 2
    # لسه ما اتغيّرش حاجة
    counted = connection.execute("SELECT count(*) FROM t").fetchone()
    assert int(counted[0]) == 3


def test_applying_trims_and_converts_and_drops_empty() -> None:
    """بعد التنفيذ: المسافات مقصوصة، العمود رقم، الصف والعمود الفاضيين اتشالوا."""
    connection = _dirty()
    plan = plan_clean(connection, "t")
    apply_clean(connection, plan)
    rows = connection.execute("SELECT name, city, amount FROM t ORDER BY name").fetchall()
    assert [row[0] for row in rows] == ["أحمد", "منى"]
    assert rows[0][1] == "القاهرة"
    assert rows[0][2] == pytest.approx(1200.50)
    assert rows[1][2] == pytest.approx(300.0)
    columns = [row[0] for row in connection.execute("DESCRIBE t").fetchall()]
    assert "note" not in columns


def test_undo_brings_back_the_columns_and_the_values() -> None:
    """التراجع بيرجّع العمود اللي اتشال والقيم اللي اتقصّت والصف اللي اتشال."""
    connection = _dirty()
    plan = plan_clean(connection, "t")
    backup = apply_clean(connection, plan)
    rows = restore(connection, "t", backup)
    assert rows == 3
    columns = [row[0] for row in connection.execute("DESCRIBE t").fetchall()]
    assert "note" in columns
    values = connection.execute("SELECT name FROM t WHERE name LIKE '%أحمد%'").fetchall()
    assert values
    assert values[0][0] == "  أحمد "


def test_a_clean_table_has_nothing_to_do_and_is_not_touched() -> None:
    """الضابط السلبي: جدول نضيف = صفر تغييرات، والتنفيذ بيرفض."""
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t (name VARCHAR, amount DOUBLE)")
    connection.execute("INSERT INTO t VALUES ('أحمد', 100), ('منى', 200)")
    plan = plan_clean(connection, "t")
    assert plan.changes == 0
    with pytest.raises(CleanError):
        apply_clean(connection, plan)
    counted = connection.execute("SELECT count(*) FROM t").fetchone()
    assert int(counted[0]) == 2


# ------------------------------------------------------------------- الحوار


def test_the_dialog_previews_then_applies_then_undoes() -> None:
    """الحوار: معاينة بالأرقام، تنفيذ بعد الموافقة، وتراجع بيرجّع الأصل."""
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.shell.table_clean_dialog import TableCleanDialog  # noqa: PLC0415

    create_app([])
    connection = _dirty()
    dialog = TableCleanDialog(connection, "t")
    plan = dialog.preview()
    assert plan is not None
    assert "3" in dialog.summary.text() or "2" in dialog.summary.text()
    assert dialog.apply_button.isEnabled() is True
    backup = dialog.confirm()
    assert backup is not None
    rows = connection.execute("SELECT count(*) FROM t").fetchone()
    assert int(rows[0]) == 2
    assert dialog.undo() == 3


def test_the_post_import_clean_button_opens_the_clean_dialog() -> None:
    """«نظّف» في لوحة بعد الاستيراد بيروح لحوار التنظيف، مش لمسح الفلاتر."""
    from omni.ui.shell import controller as controller_module  # noqa: PLC0415

    seen: list[str] = []

    class _Dummy:
        """بديل بيقول أي أداة اتنادت، من غير نافذة حقيقية."""

        def open_clean(self) -> None:
            seen.append("clean")

        def open_dedup(self) -> None:
            seen.append("dedup")

        def open_selection(self) -> None:
            seen.append("selection")

        def export_report(self) -> None:
            seen.append("report")

        def show_tab(self, _widget: object) -> None:
            seen.append("tab")

        def _on_ribbon_command(self, key: str) -> None:
            seen.append(f"ribbon:{key}")

    controller_module.Shell._on_post_import_action(_Dummy(), "clean")  # type: ignore[arg-type]
    assert seen == ["clean"]
