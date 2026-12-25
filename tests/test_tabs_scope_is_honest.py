"""كل تاب بيقول نطاقه من حالته، والضابط السالب: الحالتين ما بيتناقضوش."""

from __future__ import annotations

import duckdb
import pytest


def _connection() -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t AS SELECT range AS id, range * 2 AS amount FROM range(1,4)")
    return connection


def _window() -> object:
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    return MainWindow(DuckTableModel(_connection(), "t"), dataset_label="demo", with_shell=True)


def test_with_a_table_open_every_line_agrees_it_is_open() -> None:
    """الحالة الأولى: جدول مفتوح — السطر والشاشة وشريط الملف بيقولوا نفس الحاجة."""
    pytest.importorskip("PySide6")
    window = _window()
    shell = window.shell
    assert shell is not None
    assert shell._point_screens_at_model() == 1

    for name in ("assurance", "cross_source"):
        screen = getattr(shell, name)
        assert screen.has_source() is True, name
        assert screen.scope_note.state() == "on_file", name
        assert "t" in screen.scope_note.text()
    # تاب «التحليل» مبقاش عليه السطر: الشريط فوقه وشريط الحالة تحت بيقولوا نفس
    # الكلام، والتالت اتشال بدل ما يتكرر.
    assert not hasattr(shell.analysis, "scope_note"), "سطر النطاق رجع لتاب التحليل"
    # وشريط «الملف الحالي» بيقول نفس الكلام، مش «مفيش ملف مفتوح».
    assert window.file_context.loaded() is True
    assert "t" in window.file_context.text()


def test_without_a_table_every_line_agrees_there_is_none() -> None:
    """الحالة التانية (الضابط السالب): شاشة لسه ما خدتش مصدرها ما بتدّعيش إن فيه ملف."""
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.shell.assurance_screen import AssuranceScreen  # noqa: PLC0415
    from omni.ui.shell.scope_note import refresh_scope_note  # noqa: PLC0415

    create_app([])
    screen = AssuranceScreen("light")
    # اسم الجدول موجود، بس الشاشة نفسها مش مربوطة بيه: السطر لازم يقول مفيش جدول.
    note = refresh_scope_note(screen, source="t")
    assert screen.has_source() is False
    assert note.state() == "no_table"
    assert note.text() == "مفيش جدول مفتوح"

    # ولما تتوصّل فعلًا، السطر بيتغيّر معاها.
    connection = _connection()
    screen.set_source(connection, "t")
    assert refresh_scope_note(screen, source="t").state() == "on_file"


def test_the_tabs_that_need_something_else_say_what_they_need() -> None:
    """بنك/إقفال/ضرائب/خبراء: بيقولوا إنهم مش على الملف، ومحتاجين إيه."""
    pytest.importorskip("PySide6")
    window = _window()
    shell = window.shell
    assert shell is not None
    shell._point_screens_at_model()
    for name, needs in (
        ("bank", "كشف بنك"),
        ("month_end", "سجل أصول"),
        ("tax", "بند ومبلغ"),
        ("reviewers", "الخبراء"),
    ):
        note = getattr(shell, name).scope_note
        assert note.state() == "off_file", name
        assert needs in note.text(), name
        assert note.text().startswith("مش على الملف المفتوح")


def test_the_bank_reads_the_ledger_from_the_open_table() -> None:
    """البنوك: الدفاتر من الجدول المفتوح لما يكون دفاتر، والكشف يفضل ملف."""
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE ledger AS SELECT * FROM (VALUES "
        "('2026-01-05','دفعة عميل',1000.0,0.0),('2026-01-09','سداد مورد',0.0,400.0)"
        ") v(date, description, debit, credit)"
    )
    window = MainWindow(DuckTableModel(connection, "ledger"), dataset_label="demo", with_shell=True)
    shell = window.shell
    assert shell is not None
    shell._point_screens_at_model()
    # الدفاتر اتقرت من الجدول المفتوح، وسطر النطاق بيقول كده.
    assert shell._bank_book_lines == 2
    note = shell.bank.scope_note
    # نص واحد بيقول الجزئين: الدفاتر من الملف، والكشف لسه مطلوب.
    assert note.state() == "partial"
    assert note.text().startswith("الدفاتر بتتقرا من الملف المفتوح")
    assert "كشف بنك" in note.text()

    # الضابط السالب: جدول مش دفاتر → مفيش بنود، والسطر بيرجع يقول إنها محتاجة الاتنين.
    plain = duckdb.connect()
    plain.execute("CREATE TABLE t AS SELECT range AS id FROM range(1,4)")
    window2 = MainWindow(DuckTableModel(plain, "t"), dataset_label="demo", with_shell=True)
    window2.shell._point_screens_at_model()
    assert window2.shell._bank_book_lines == 0
    assert window2.shell.bank.scope_note.text().startswith("مش على الملف المفتوح")


def test_the_month_end_reads_the_asset_register_from_the_open_table() -> None:
    """الإقفال: سجل الأصول من الجدول المفتوح، وملف الاستحقاقات يفضل ملف."""
    pytest.importorskip("PySide6")
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE assets AS SELECT * FROM (VALUES "
        "('سيارة','2024-01-01',120000.0,60,0.0),('حاسب','2024-06-01',30000.0,36,0.0)"
        ") v(asset, acquired, cost, life_months, accumulated)"
    )
    window = MainWindow(DuckTableModel(connection, "assets"), dataset_label="demo", with_shell=True)
    shell = window.shell
    assert shell is not None
    shell._point_screens_at_model()
    assert shell._month_end_assets is True
    assert shell.month_end.scope_note.state() == "partial"
    assert shell.month_end.scope_note.text().startswith("سجل الأصول بيتقرا من الملف المفتوح")

    # الضابط السالب: جدول مش سجل أصول → الشاشة ما بتدّعيش إنها قارية حاجة.
    plain = duckdb.connect()
    plain.execute("CREATE TABLE t AS SELECT range AS id FROM range(1,3)")
    window2 = MainWindow(DuckTableModel(plain, "t"), dataset_label="demo", with_shell=True)
    window2.shell._point_screens_at_model()
    assert window2.shell._month_end_assets is False
    assert window2.shell.month_end.scope_note.text().startswith("مش على الملف المفتوح")
