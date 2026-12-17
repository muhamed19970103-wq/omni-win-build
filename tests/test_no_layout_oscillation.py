"""الشاشة الرئيسية ما بتهتزش وهي ساكنة.

المستخدم شاف الواجهة بتتهز بلا توقف على ويندوز (0.1.9). السبب كان حلقة
تغذية راجعة: `DataTable._snap_view_height` كانت بتحسب المساحة المتاحة من
ارتفاع الجدول نفسه، وبعدها تنادي `setFixedHeight` على الشبكة — والتثبيت
بيغيّر ارتفاع الجدول، والارتفاع الجديد بيغيّر المساحة، فالشبكة تتنقل بين
حالتين للأبد (٤٠ تغيير مقاس في ٣ ثواني، و~٧٪ من الكور محروق على الفاضي).

التست ده بيعيّن `geometry()` كل ٥٠ مللي لمدة ٣ ثواني من غير أي إدخال، على
المقاسات اللي الشاشة بتشتغل عليها فعلًا، وبيفشل لو أي widget اتحرك.
"""

from __future__ import annotations

import time

import duckdb
import pytest
from PySide6.QtWidgets import QApplication, QWidget

from omni.samples import payloads as sample_payloads
from omni.templates import as_payload as template_payloads
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel
from omni.ui.shell.home import HomeScreen

SIZES = ((1366, 768), (1356, 847), (1920, 1080), (1280, 720))
SAMPLES = 60
INTERVAL_S = 0.05
PREVIEW_ROWS = 3


def _home_at(width: int, height: int) -> tuple[QApplication, HomeScreen, object, object]:
    create_app([])
    application = QApplication.instance()
    connection = duckdb.connect()
    connection.execute("CREATE TABLE src(id INTEGER, name VARCHAR, amount DOUBLE)")
    connection.execute(
        "INSERT INTO src VALUES (1, 'أحمد', 100.5), (2, 'سارة', 200.25), (3, 'محمد', 300.0)"
    )
    window = main_window(
        DuckTableModel(connection, "src"),
        dataset_label="",
        with_shell=True,
        templates=template_payloads(),
        samples=sample_payloads(),
    )
    window.resize(width, height)
    window.show()
    application.processEvents()
    home = window.findChildren(HomeScreen)[0]
    home.set_preview(
        ["رقم", "الاسم", "المبلغ"],
        [(1, "أحمد", 100.5), (2, "سارة", 200.25), (3, "محمد", 300.0)],
        {"المبلغ"},
    )
    # مشروع مفتوح: الحالة الفاضية مش ظاهرة، والمعاينة هي اللي واخدة المساحة.
    for attribute in ("empty_card", "empty"):
        widget = getattr(home, attribute, None)
        if widget is not None:
            widget.setVisible(False)
    for _ in range(6):
        application.processEvents()
        time.sleep(0.02)
    return application, home, window, connection


def _watched(home: HomeScreen) -> dict[str, QWidget]:
    table = home.preview_table
    return {
        "HomeScreen": home,
        "preview_card": home.preview_card,
        "preview_table": table,
        "preview_table.view": table.view,
        "preview_table.viewport": table.view.viewport(),
        "preview_table.footer": table.footer,
    }


@pytest.mark.parametrize(("width", "height"), SIZES)
def test_no_layout_oscillation(width: int, height: int) -> None:
    """مفيش widget بيغيّر مقاسه من غير إدخال — الشاشة ثابتة."""
    application, home, window, connection = _home_at(width, height)
    widgets = _watched(home)
    start = {
        name: (w.geometry().x(), w.geometry().y(), w.width(), w.height())
        for name, w in widgets.items()
    }
    changes: dict[str, int] = dict.fromkeys(widgets, 0)
    for _ in range(SAMPLES):
        application.processEvents()
        time.sleep(INTERVAL_S)
        for name, widget in widgets.items():
            now = (widget.geometry().x(), widget.geometry().y(), widget.width(), widget.height())
            if now != start[name]:
                changes[name] += 1
    moving = {name: count for name, count in changes.items() if count > 1}
    window.close()
    connection.close()
    assert not moving, f"الشاشة بتهتز على {width}x{height}: {moving} من {SAMPLES} عيّنة"


@pytest.mark.parametrize(("width", "height"), SIZES)
def test_the_preview_footer_is_reachable(width: int, height: int) -> None:
    """التذييل («عرض ١ إلى ٣ من ٣ صفوف») يوصل له المستخدم على أي ارتفاع.

    الشاشة الرئيسية بقت جوه `QScrollArea`: على ارتفاع ٧٦٨ المحتوى أطول من
    النافذة، فالتذييل تحت الطيّة — بس النافذة بتتمرّر وبيوصل له. قبل كده كان
    بيتقصّ برّه النافذة ومفيش طريقة تشوفه (DF-272).
    """
    _, home, window, connection = _home_at(width, height)
    table = home.preview_table
    scroll = home._scroll
    scroll.ensureWidgetVisible(table.footer, 0, 0)
    application = QApplication.instance()
    application.processEvents()
    viewport = scroll.viewport()
    footer_top = table.footer.mapTo(viewport, table.footer.rect().topLeft()).y()
    footer_bottom = table.footer.mapTo(viewport, table.footer.rect().bottomLeft()).y()
    visible = footer_top >= 0 and footer_bottom <= viewport.height()
    window.close()
    connection.close()
    where = f"{footer_top}..{footer_bottom} في {viewport.height()}"
    assert visible, f"{width}x{height}: التذييل بين {where} — مش بيوصل له"


@pytest.mark.parametrize(("width", "height"), SIZES)
def test_the_preview_shows_three_whole_rows(width: int, height: int) -> None:
    """٣ صفوف كاملة بلا صف مقطوع: الجدول بياخد ارتفاع محتواه مش المساحة."""
    _, home, window, connection = _home_at(width, height)
    table = home.preview_table
    visible_rows = table.visible_rows()
    window.close()
    connection.close()
    assert visible_rows >= PREVIEW_ROWS, (
        f"{width}x{height}: المعاينة بتوري {visible_rows} صف كامل من {PREVIEW_ROWS}"
    )
