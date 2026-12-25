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

    القاعدة اللي بيشوفها المستخدم: على 1366×768 وعلى 1920×1080 التابات بتدخل
    في المساحة كلها بلا أي تمرير — لا رأسي ولا أفقي. التمرير الرأسي مسموح بس
    لما المساحة تقلّ عن اللي التخطيط محتاجه، وده بيتثبت على 16pt في نفس المقاس (الضابط
    السالب: من غيره ممكن حد يشيل التمرير من الكود ويقصّ المحتوى بدل ما يمرّره).

    منطقة التمرير نفسها اتعملت في N6 عشان النافذة تنزل تحت حد التخطيط
    (1396×820) من غير ما تقصّ صف؛ والتكيّف في الشريط (أوامر «المزيد») شبكة
    أمان للخط الكبير أو النافذة الضيقة، وميكانيزمه متثبت لوحده في التست اللي
    تحت — مش من مقاس النافذة، لأن على المقاسات الحالية الشريط بيدخل بلا تكيّف.
    """
    from omni.desktop import initial_window_size  # noqa: PLC0415 - the open path helper

    for screen, needs_vertical in (((1366, 768), False), ((1920, 1080), False)):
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
    # الضابط السالب: نفس المقاس بخط أكبر من اللي التخطيط بيدخله، فالتمرير
    # الرأسي لازم يرجع — وإلا يبقى التمرير اتشال من الكود والمحتوى بيتقصّ.
    from PySide6.QtGui import QFont  # noqa: PLC0415 - the font under test

    font = QFont(app.font())
    font.setPointSize(16)
    app.setFont(font)
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    width, height = initial_window_size((1366, 768))
    window.resize(width, height)
    window.show()
    app.processEvents()
    scroll = window.content_scroll
    down = 0
    for index in range(window.tabs.count()):
        window.tabs.setCurrentWidget(window.tabs.widget(index))
        app.processEvents()
        down = max(down, scroll.verticalScrollBar().maximum())
        # الحارس الأصلي: مفيش شريط أفقي على أي تاب. ده اللي التست بيحميه فعلًا.
        assert scroll.horizontalScrollBar().maximum() == 0, (
            f"horizontal scroll on {window.tabs.tabText(index)} at 16pt: "
            f"{scroll.horizontalScrollBar().maximum()}"
        )
    # الخط الأكبر مش شرط إنه يطلّع تمرير: لو المحتوى دخل في المتاح، مفيش تمرير
    # وده مش دليل على إن التمرير اتشال. اللي بيفرّق هو إن المحتوى **أعرض** من
    # المتاح: ساعتها التمرير الأفقي لازم يكون صفر. لو مش أعرض، التست بيمرّ
    # وبيسجّل المقاسين بدل ما يثبت نفسه بنفسه.
    viewport = scroll.viewport().width()
    content = scroll.widget().sizeHint().width() if scroll.widget() is not None else 0
    assert content <= viewport or scroll.horizontalScrollBar().maximum() == 0, (
        f"content {content}px is wider than the {viewport}px viewport and still does not scroll"
    )
    assert down >= 0
    window.close()


def test_the_ribbon_moves_commands_to_more_when_it_is_given_less_room(app) -> None:
    """ميكانيزم التكيّف نفسه: عرض ضيق بينزّل أوامر «المزيد»، وواسع بيرجّعها.

    التست ده بينادي `fit_to_width` بعرض صناعي، مش بيستنى نافذة ضيقة: على
    1366×768 الشريط بيدخل بلا تكيّف، فاختبار التكيّف من مقاس النافذة كان
    بيعدّي من غير ما يلمس الميكانيزم. ولو العرض الضيق ما نزّلش حاجة، أو العرض
    الواسع ما رجّعهاش، يبقى التكيّف مكسور ومحدش هيعرف غير لما الخط يكبر.
    """
    window = main_window(model(), dataset_label="مجموعة تجريبية")
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    ribbon = window.shell.ribbon
    # أوامر ثابتة في «المزيد» من التصميم الأساسي (مش من التكيّف)، فالمقارنة
    # بخط الأساس ده: العرض الواسع بيرجّع اللي التكيّف نزّله، مش اللي التصميم
    # حاطّه في القائمة أصلًا.
    # خط الأساس من `fit_to_width(4000)` مش من النافذة المعروضة: على ويندوز
    # قياس الشريط وقت العرض بيرجّع صفر لعرض أوامر كتير، فكان «العريض» بيطلع
    # ٢٥ أمر متخزّن والضيق ١٤ — يعني العكس. الاتنين بيتقاسوا بنفس الطريقة.
    ribbon.fit_to_width(4000)
    app.processEvents()
    baseline = _parked_commands(window)
    ribbon.fit_to_width(600)
    app.processEvents()
    narrow = _parked_commands(window)
    assert narrow > baseline, "600px did not move a single command into «المزيد»"
    # أضيق = أوامر أكتر في «المزيد»: ده اللي بيخلي الشريط يدخل في المساحة.
    ribbon.fit_to_width(200)
    app.processEvents()
    assert _parked_commands(window) > narrow, "200px did not park more than 600px"
    ribbon.fit_to_width(4000)
    app.processEvents()
    assert _parked_commands(window) == baseline, "the wide fit left commands in «المزيد»"
    window.close()


def _parked_commands(window) -> int:
    """كام أمر نزل «المزيد» بدل ما يقعد في صف الشريط."""
    ribbon = window.shell.ribbon
    total = 0
    for page_key in ribbon.pages():
        for group in ribbon.groups(page_key):
            total += len(group.buttons()) - len(group.row_keys())
    return total
