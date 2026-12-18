"""شريط الأوامر بيلاقي مكانه من غير سكرول ومن غير ما يوسّع النافذة."""

from __future__ import annotations

import pytest


def _window() -> object:
    import duckdb  # noqa: PLC0415 - استيراد وقت الحاجة

    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t AS SELECT range AS id FROM range(1,4)")
    return MainWindow(DuckTableModel(connection, "t"), dataset_label="demo", with_shell=True)


def test_the_ribbon_has_no_scroll_area() -> None:
    """مفيش شريط تمرير في شريط الأوامر — ده كان حل مؤقت ومش مسلَّم."""
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QScrollArea  # noqa: PLC0415 - استيراد وقت الحاجة

    window = _window()
    ribbon = window.shell.ribbon
    assert ribbon.findChildren(QScrollArea) == []


def test_the_ribbon_fits_a_laptop_width() -> None:
    """عرض الشريط المطلوب أقل من عرض لابتوب، فما بيوسّعش النافذة ولا بيقصّها."""
    pytest.importorskip("PySide6")
    window = _window()
    ribbon = window.shell.ribbon
    assert ribbon.sizeHint().width() <= 1000
    assert window.minimumSizeHint().width() <= 1000


def test_the_more_menu_keeps_every_command_reachable() -> None:
    """الأوامر اللي خرجت من الشريط لسه موجودة في «المزيد» وبتشتغل."""
    pytest.importorskip("PySide6")
    window = _window()
    ribbon = window.shell.ribbon
    seen: list[str] = []
    # الشِل موصول بالأوامر دي، وبعضها بيفتح حوار مودال. التست بيفصل الوصلة
    # عشان يسجّل الطلب بدالها، مش عشان يفتح الحوار.
    ribbon.command.disconnect()
    ribbon.command.connect(seen.append)
    for key in ("trial_balance", "account_statement", "cross_source", "dashboard_export"):
        ribbon.button(key).click()
    assert seen == ["trial_balance", "account_statement", "cross_source", "dashboard_export"]
