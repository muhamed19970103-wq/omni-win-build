"""The main screen: right-to-left, wired, and renderable without a display."""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from omni.commercial.state import STATE_ENV
from omni.desktop import build_window

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from omni.ui.app import apply_theme, create_app, main_window
from omni.ui.grid import DuckTableModel
from omni.ui.theme import dark_theme, light_theme, stylesheet


def model() -> DuckTableModel:
    """A small dataset, enough to exercise every panel."""
    frame = pd.DataFrame(
        {
            "finding": ["نقص مستندات", "خطأ تسجيل", "تأخر سداد"],
            "amount": [1200.5, -350.0, 98000.0],
            "region": [1, 2, 3],
        }
    )
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


@pytest.fixture(scope="module")
def app():
    """One application for the whole module."""
    return create_app([])


@pytest.mark.usefixtures("app")
def test_the_window_reads_right_to_left() -> None:
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    assert window.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert window.grid.layoutDirection() == Qt.LayoutDirection.RightToLeft
    window.close()


@pytest.mark.usefixtures("app")
def test_every_panel_is_present() -> None:
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    assert window.catalog.topLevelItemCount() == 1
    assert window.catalog.topLevelItem(0).childCount() == 3
    assert window.review.count() == len(window.review_items) == 0
    assert window.cell_label.text() != ""
    window.close()


@pytest.mark.usefixtures("app")
def test_selecting_a_cell_names_its_source() -> None:
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    window.grid.setCurrentIndex(window.grid.model().index(1, 2))
    assert "amount" in window.cell_label.text()
    assert "الصف 2" in window.provenance_label.text()
    assert "finding" in window.row_text.toPlainText()
    window.close()


@pytest.mark.usefixtures("app")
def test_the_row_number_column_sits_where_reading_starts() -> None:
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    assert window.grid.verticalHeader().isVisible() is False
    window.grid.setCurrentIndex(window.grid.model().index(0, 0))
    assert "رقم الصف" in window.cell_label.text()
    window.close()


def test_the_docks_show_no_buttons() -> None:
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    for dock in (window.source_dock, window.findChild(type(window.source_dock), "catalogDock")):
        assert dock is not None
        assert dock.features() == dock.DockWidgetFeature.NoDockWidgetFeatures
    assert window.grid.isCornerButtonEnabled() is False
    window.close()


def test_the_last_row_is_reachable() -> None:
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    window.go_to_last_row()
    assert window.grid.currentIndex().row() == 2
    window.close()


def test_a_screen_renders_to_an_image(app, tmp_path: Path) -> None:
    apply_theme(app, "light")
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    window.resize(900, 620)
    window.show()
    app.processEvents()
    target = tmp_path / "screen.png"
    assert window.grab().save(str(target))
    assert target.stat().st_size > 5_000
    window.close()


def test_the_dark_theme_paints_the_same_screen(app, tmp_path: Path) -> None:
    apply_theme(app, "dark")
    window = main_window(model(), dataset_label="مجموعة تجريبية", theme_name="dark")
    window.resize(900, 620)
    window.show()
    app.processEvents()
    target = tmp_path / "screen-dark.png"
    assert window.grab().save(str(target))
    assert target.stat().st_size > 5_000
    apply_theme(app, "light")
    window.close()


def test_both_themes_hide_the_scrollbar_arrows() -> None:
    """A default arrow button would paint a white box on the dark theme."""
    for theme in (light_theme(), dark_theme()):
        sheet = stylesheet(theme)
        assert "QScrollBar::add-line" in sheet
        assert "QScrollBar::sub-line" in sheet
        assert sheet.count("0px") >= 2


def test_loading_a_csv_goes_through_columnar_storage_with_a_memory_ceiling(
    tmp_path, monkeypatch
) -> None:
    """The window's own load path writes Parquet to disk and keeps a ceiling on the connection."""
    monkeypatch.setenv(STATE_ENV, str(tmp_path / "state"))
    csv = tmp_path / "moves.csv"
    csv.write_text("id,amount\n" + "\n".join(f"{i},{i * 2}" for i in range(1, 501)), "utf-8")
    _app, window, _facts = build_window(["--check"])
    result = window.load_path(csv, "moves")
    assert result["rows"] == 500
    stored = list((tmp_path / "state" / "storage").rglob("*.parquet"))
    assert stored, "the CSV was not written as Parquet"
    limit = window._model.connection.execute("SELECT current_setting('memory_limit')").fetchone()
    assert limit is not None
    assert limit[0]
    assert window._model.page_stats()["key_paging"] in (0, 1)
    window.close()


def test_the_window_opens_inside_a_1366x768_laptop_screen() -> None:
    """كان بيفتح على 1440×900 ثابت، يعني أكبر من شاشة لابتوب 1366×768 (DF-160)."""
    from omni.desktop import initial_window_size  # noqa: PLC0415 - the helper under test

    assert initial_window_size((1366, 768)) == (1366, 768)
    assert initial_window_size((1280, 720)) == (1280, 720)
    assert initial_window_size((1920, 1080)) == (1440, 900)
    # شاشة أصغر من الأرضية: بنفضل على الأرضية بدل ما نصغّر لدرجة تكسر التخطيط.
    assert initial_window_size((1024, 600)) == (1280, 720)


@pytest.mark.usefixtures("app")
def test_the_window_really_shrinks_to_1280x720() -> None:
    """المقاس مش محبوس: `minimumSize` = 0×0، والنافذة بتقبل 1280×720 فعلًا."""
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    window.resize(1280, 720)
    QApplication.processEvents()
    assert (window.width(), window.height()) == (1280, 720)
    window.close()


def test_n6_the_window_stays_inside_the_screen_after_show(app) -> None:
    """N6: القياس على مسار الفتح الحقيقي — `resize` ثم `show` — وبعد `show`.

    الـlayout جوّه التبويبات بيفرض حدًا أدنى ~1396×820، وQt بيطبّقه عند
    `show()`. القياس قبل `show()` كان بيقول 1366×768 والنافذة اللي المستخدم
    بيشوفها كانت 1396×820 على لابتوب 1366×768. المقاس بيتحدد صريح هنا، مش من
    شاشة المكنة (offscreen بيرجع 800×800).
    """
    from omni.desktop import initial_window_size  # noqa: PLC0415 - the open path helper

    for screen in ((1366, 768), (1280, 720)):
        window = main_window(model(), dataset_label="مجموعة تجريبية")
        width, height = initial_window_size(screen)
        window.resize(width, height)
        window.show()
        app.processEvents()
        assert (window.width(), window.height()) <= screen, (
            screen,
            (window.width(), window.height()),
        )
        hint = window.minimumSizeHint()
        assert hint.width() <= screen[0], (screen, hint.width())
        assert hint.height() <= screen[1], (screen, hint.height())
        window.close()


def test_the_content_scroll_has_no_horizontal_bar(app) -> None:
    """حارس منطقة التمرير: النافذة بتفتح على مقاس الشاشة، ومفيش بار أفقي.

    منطقة التمرير اتعملت في N6 عشان النافذة تنزل تحت حد التخطيط (1396×820)
    من غير ما تقصّ صف. وسياسة العرض `Ignored` على التبويبات هي اللي منعت البار
    الأفقي (كان `h_max = 35` لأن `QTabWidget.minimumSizeHint` = 876 والمتاح
    841). مفيش تست كان بيحرس الاتنين دول، فأي تعديل بيرجّع البار بيمرّ صامت.
    """
    from omni.desktop import initial_window_size  # noqa: PLC0415 - the open path helper

    for screen, needs_vertical in (((1366, 768), True), ((1920, 1080), False)):
        window = main_window(model(), dataset_label="مجموعة تجريبية")
        width, height = initial_window_size(screen)
        window.resize(width, height)
        window.show()
        app.processEvents()
        scroll = window.content_scroll
        assert scroll is not None, "the window content is not in a scroll area"
        assert (window.width(), window.height()) <= screen
        assert scroll.horizontalScrollBar().maximum() == 0, (
            f"horizontal scroll on {screen}: {scroll.horizontalScrollBar().maximum()}"
        )
        vertical = scroll.verticalScrollBar().maximum()
        if needs_vertical:
            assert vertical > 0, f"nothing to scroll on {screen}, the panel would be squeezed"
        else:
            assert vertical == 0, f"content still scrolls on {screen}: {vertical}"
        window.close()


def test_the_guard_notices_when_the_width_policy_goes_away(app) -> None:
    """التحكم السالب: رجّع سياسة العرض القديمة، والبار الأفقي لازم يرجع."""
    from PySide6.QtWidgets import QSizePolicy  # noqa: PLC0415 - the policy under test

    from omni.desktop import initial_window_size  # noqa: PLC0415

    window = main_window(model(), dataset_label="مجموعة تجريبية")
    window.tabs.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
    width, height = initial_window_size((1366, 768))
    window.resize(width, height)
    window.show()
    app.processEvents()
    assert window.content_scroll.horizontalScrollBar().maximum() > 0, (
        "removing the width policy did not bring the horizontal bar back, "
        "so the guard above proves nothing"
    )
    window.close()
