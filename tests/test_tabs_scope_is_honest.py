"""كل تاب بيقول نطاقه: على الملف المفتوح، ولا محتاج حاجة تانية."""

from __future__ import annotations

import duckdb
import pytest


def _window() -> object:
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t AS SELECT range AS id, range * 2 AS amount FROM range(1,4)")
    return MainWindow(DuckTableModel(connection, "t"), dataset_label="demo", with_shell=True)


def test_the_tabs_that_read_the_file_say_so() -> None:
    """التابات اللي بتقرا الملف المفتوح بتكتب اسمه على سطر النطاق."""
    pytest.importorskip("PySide6")
    window = _window()
    shell = window.shell
    assert shell is not None
    assert shell._apply_scope_notes("t") >= 5
    for name in ("analysis", "assurance", "cross_source"):
        screen = getattr(shell, name)
        assert screen.scope_note.state() == "on_file"
        assert "t" in screen.scope_note.text()


def test_the_tabs_that_need_something_else_say_what_they_need() -> None:
    """بنك/إقفال/ضرائب/خبراء: بيقولوا إنهم مش على الملف، ومحتاجين إيه."""
    pytest.importorskip("PySide6")
    window = _window()
    shell = window.shell
    assert shell is not None
    shell._apply_scope_notes("t")
    for name, needs in (
        ("bank", "كشف بنك"),
        ("month_end", "سجل أصول"),
        ("tax", "بند ومبلغ"),
        ("reviewers", "الخبراء"),
    ):
        note = getattr(shell, name).scope_note
        assert note.state() == "off_file"
        assert needs in note.text()
        # ومفيش ادعاء إنها على الملف المفتوح (النص بيبدأ بنفي واضح).
        assert note.text().startswith("مش على الملف المفتوح")
