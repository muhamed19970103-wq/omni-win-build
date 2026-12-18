"""الصفحة بلا تمرير: من 1366×768 وطالع، والتمرير جوّه المحتوى بس.

القاعدة (قرار main): على 1366×768 كل تاب بلا تمرير رأسي أو أفقي · على 1024×768
مفيش تمرير أفقي ولوحة الكتالوج مقفولة افتراضيًا وبزرار واحد تتفتح · وعلى
900×600 الضابط السالب: التمرير الرأسي بيرجع لما المساحة ما تكفيش.

من غير الضابط السالب، الأرقام صفر على 1366 ما تثبتش إن المحتوى بيوصل فعلًا —
ممكن يكون التمرير اتشال من الكود وبقى بيقص المحتوى بدل ما يمرّره.
"""

from __future__ import annotations

import duckdb
import pytest

pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication

from omni.ui.app import create_app  # noqa: E402 - بعد تخطي غياب PySide6
from omni.ui.grid import DuckTableModel  # noqa: E402
from omni.ui.window import MainWindow  # noqa: E402


def _pump(rounds: int = 10) -> None:
    """لف دورة أحداث، لأن الأبعاد بتتحسب في أحداث العرض مش عند البناء."""
    for _ in range(rounds):
        QApplication.processEvents()


def _window(width: int, height: int) -> object:
    """نافذة بمقاس معروف، وكل شاشاتها مربوطة بجدول مفتوح."""
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE t AS SELECT range AS a, range * 2 AS b, range * 3 AS c FROM range(6)"
    )
    create_app([])
    window = MainWindow(DuckTableModel(connection, "t"), dataset_label="demo", with_shell=True)
    window.resize(width, height)
    window.show()
    window.shell._point_screens_at_model()
    _pump()
    return window


def _scrolls(window: object) -> list[tuple[str, int, int]]:
    """كل تاب بيرجّع تمرير صفحة: (الاسم، أفقي، رأسي)."""
    tabs = window.tabs
    found: list[tuple[str, int, int]] = []
    for index in range(tabs.count()):
        page = tabs.widget(index)
        tabs.setCurrentWidget(page)
        _pump(8)
        scroll = window.content_scroll
        across = scroll.horizontalScrollBar().maximum()
        down = scroll.verticalScrollBar().maximum()
        if across or down:
            found.append((type(page).__name__, across, down))
    return found


def test_at_1366_by_768_no_tab_scrolls_the_page() -> None:
    """المقاس اللي الشل متبني عليه: صفر تمرير في الاتجاهين على كل تاب."""
    window = _window(1366, 768)
    assert window.tabs.count() >= 10, "the tab count dropped, so the sweep would be partial"
    assert _scrolls(window) == []


def test_at_1024_by_768_the_catalog_is_closed_and_nothing_scrolls_across() -> None:
    """شاشة أصغر: الكتالوج مقفول افتراضيًا، ومفيش تمرير أفقي على أي تاب."""
    window = _window(1024, 768)
    assert window.catalog_dock.isVisible() is False, "the catalog must close itself under 1200px"
    across = [name for name, side, _down in _scrolls(window) if side]
    assert across == [], f"tabs scrolling sideways at 1024x768: {across}"
    assert window.content_scroll.viewport().width() >= 800, "the content lost the catalog's room"


def test_the_catalog_button_opens_the_panel_again() -> None:
    """الزرار بيرجّع اللوحة: مش زرار بيفتح فراغ."""
    window = _window(1024, 768)
    assert window.catalog_dock.isVisible() is False
    assert window.toggle_catalog() is True
    _pump()
    assert window.catalog_dock.isVisible() is True
    assert window.toggle_catalog() is False
    _pump()
    assert window.catalog_dock.isVisible() is False


def test_the_negative_control_a_smaller_window_scrolls_down_again() -> None:
    """الضابط السالب: على 900×600 المساحة ما تكفيش، فالتمرير الرأسي بيرجع."""
    window = _window(900, 600)
    down = [name for name, _side, vertical in _scrolls(window) if vertical]
    assert down, "no tab scrolls at 900x600 either, so the guard proves nothing"
