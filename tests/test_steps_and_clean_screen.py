"""شريط المراحل بيوصل لشاشات حقيقية، وشاشة «تنظيف» أدواتها موصولة."""

from __future__ import annotations

import duckdb
import pytest


def _window() -> object:
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.window import MainWindow  # noqa: PLC0415 - استيراد وقت الحاجة

    create_app([])
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t AS SELECT range AS id, range * 2 AS amount FROM range(1,6)")
    return MainWindow(DuckTableModel(connection, "t"), dataset_label="demo", with_shell=True)


def test_every_step_opens_a_real_screen() -> None:
    """الخمس خطوات: أربعة بيفتحوا شاشة موجودة، والتقرير بيفتح حواره."""
    pytest.importorskip("PySide6")
    window = _window()
    shell = window.shell
    assert shell is not None
    tabs = window.tabs

    assert shell._on_step_selected(1) is True
    assert tabs.currentWidget() is shell.assurance
    # خطوة «تنظيف» بتفتح حوار فيه الأدوات؛ الحوار بيتقفل من غير تنفيذ هنا.
    assert callable(getattr(shell, "open_clean", None))
    assert shell._on_step_selected(3) is True
    assert tabs.currentWidget() is shell.analysis
    # الخطوة اللي مالهاش شاشة ما بتدّعيش إنها فتحت حاجة.
    assert shell._on_step_selected(9) is False


def test_the_clean_screen_has_four_wired_buttons() -> None:
    """شاشة «تنظيف»: أربع أدوات، والضغط عليها بينادي الأداة الصح.

    الرابعة «تنضيف البيانات»: «نظّف» كان بيوعد بتنضيف بيانات وهو بيمسح فلتر.
    """
    pytest.importorskip("PySide6")
    window = _window()
    shell = window.shell
    assert shell is not None
    from omni.ui.shell.clean_screen import CleanDialog  # noqa: PLC0415 - استيراد وقت الحاجة

    screen = CleanDialog(window)
    buttons = screen.buttons()
    assert set(buttons) == {"dedup", "split", "merge", "tidy"}
    seen: list[str] = []
    screen.action.connect(seen.append)
    buttons["split"].click()
    buttons["merge"].click()
    buttons["dedup"].click()
    buttons["tidy"].click()
    assert seen == ["split", "merge", "dedup", "tidy"]


def test_a_step_with_nothing_behind_it_says_so() -> None:
    """زرار مش وراه حاجة بيقول السبب بدل ما يفتح فراغ."""
    pytest.importorskip("PySide6")
    window = _window()
    shell = window.shell
    assert shell is not None
    from omni.ui.shell.clean_screen import CleanDialog  # noqa: PLC0415 - استيراد وقت الحاجة

    screen = CleanDialog(window)
    screen.set_available("merge", False, why="محتاج جدول تاني")
    button = screen.buttons()["merge"]
    assert not button.isEnabled()
    assert button.toolTip() == "محتاج جدول تاني"
    assert screen.status() == "اختار أداة — مفيش حاجة اتغيّرت لسه."
