"""The ribbon: five tabs, one row of commands, and nothing that only looks wired.

Every button is pressed here and the effect is checked in the widget it claims to
change. A button that only raises a notification would pass a weaker test and
fail the reader, so none of these tests accept one.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from openpyxl import load_workbook
from PySide6.QtWidgets import QApplication, QFileDialog

from omni.ui import b_theme
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel


def model() -> DuckTableModel:
    """A small dataset, enough for the table commands to have something to act on."""
    frame = pd.DataFrame(
        {
            "finding": ["نقص مستندات", "خطأ تسجيل", "تأخر سداد", "فرق جرد"],
            "amount": [1200.5, -350.0, 98000.0, 42.0],
        }
    )
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


@pytest.fixture(scope="module", autouse=True)
def app():
    """One application for the whole module."""
    return create_app([])


@pytest.fixture
def window():
    """A window with the shell, and therefore the ribbon, installed."""
    win = main_window(model(), dataset_label="مجموعة تجريبية", with_shell=True)
    win.show()
    QApplication.instance().processEvents()
    yield win
    win.close()


def test_the_ribbon_has_the_design_five_tabs(window) -> None:
    """One tab per area of the work, and one page of commands behind each."""
    ribbon = window.shell.ribbon
    assert ribbon.pages() == ["home", "data", "analysis", "review", "reports"]
    # 2026-12-22: اسمين الصفحتين اتغيّروا بقرار محمد («المراجعة» بقت «قرارات
    # الصفوف»، و«التقارير» بقت «القوالب») عشان الاسم يقول اللي جواه لمحاسب.
    # الصفحات نفسها خمسة زي ما هي، والمفاتيح ماغيّرتش، فالتأكيد على الأسماء بس.
    assert [ribbon.tab(key).text() for key in ribbon.pages()] == [
        "الرئيسية",
        "البيانات",
        "التحليل",
        "قرارات الصفوف",
        "القوالب",
    ]
    assert ribbon.page() == "home"


def test_choosing_a_tab_shows_its_own_commands(window) -> None:
    """The body follows the tab, and only one page is on screen at a time."""
    ribbon = window.shell.ribbon
    home_page = ribbon.body.currentWidget()
    assert ribbon.set_page("data") is True
    assert ribbon.body.currentWidget() is not home_page
    assert ribbon.tab("data").isChecked() is True
    assert ribbon.tab("home").isChecked() is False
    assert ribbon.set_page("nowhere") is False, "an unknown tab changes nothing"
    assert ribbon.page() == "data"


def test_every_button_is_wired_to_the_command_line(window) -> None:
    """Each button carries a key, and pressing it sends that key.

    The shell's own handler is disconnected first, so this checks the button
    wiring alone: a button with no key behind it would send nothing.
    """
    ribbon = window.shell.ribbon
    ribbon.command.disconnect()
    fired: list[str] = []
    ribbon.command.connect(fired.append)
    try:
        for key, button in ribbon.buttons().items():
            button.click()
            assert fired[-1] == key
        assert fired == list(ribbon.buttons())
    finally:
        ribbon.command.connect(window.shell._on_ribbon_command)
    # 23: the dashboard button joined the ribbon in 88177f6, when the first
    # dashboard screen landed; this guard was left at the 22 it had before.
    # 24: export_report joined the table group beside the Excel export in the
    # report-export round, so the guard counts it too.
    # 25: cross_source joined the same group beside export_report when the
    # source-comparison screen was wired.
    # 26: dashboard_export joined the same table group when the dashboard became
    # exportable as one HTML page.
    # 28: the tax group opened on the reports page with two commands — the tax
    # screen, and exporting the computation it shows (DF-74: no screen, command
    # or export reached any tax figure).
    # 30: trial_balance and account_statement joined the reports page when the
    # two statements became reachable from the window (DF-134: the statement
    # screens existed and no button opened them). Both are pressed above, so
    # they are wired to the command line like the rest.
    # 35: five more commands arrived after that guard was set — catalog (the
    # catalog panel's own button, when it started closing itself under 1200px),
    # select_export and export_selected (exporting the selected rows), and split
    # and merge (the two clean-up dialogs in the data page). The list is compared
    # key by key with `ribbon.buttons()` above, so the number is a record of what
    # the ribbon carries, not the thing being tested: every one of the 35 was
    # pressed and sent its key.
    # 44: find_errors joined the move group when the general error scanner
    # landed (duplicates, outliers and format issues in one findings table).
    # Pressed above like the rest, so it sends its key too.
    # 45 بعد ما اتضاف «صدّر كل الشيتات» في شريط الجدول (0.1.17): أمر جديد
    # وله معالج حقيقي، والعدد القديم كان 44.
    # 46: أمر «PDF → إكسل» في «المزيد» بقى معروض في 0.1.19 (الفلاج اتفتح بعد
    # PASS الفريق)، والعدد القديم كان 45.
    # 2026-12-22: «المسار» بقى مايتضافش للشريط لما مفيش مسار وراه (قاعدة
    # «مفيش زرار ميت»: النافذة اللي بتتبني من غير رسم مالهاش `pipeline`)،
    # و«المحرّكات» اتضاف في صفحة التحليل لأنه كان تاب مفيش أي طريق ظاهر ليه
    # غير Ctrl+Tab. الاتنين اتغيّروا في المنتج، فالصافي 46 زي ما كان.
    # 2026-12-23: «كشف حساب عميل» بقى أمر في صفحة التقارير: كشف الحساب كان
    # بيطلع ملف على القرص وبس، من غير شاشة ولا رصيد افتتاحي. زرار واحد جديد.
    # 2026-12-24: «قارن نسختين» و«ليه القيمة دي كده؟» في «المزيد» جوه مجموعة
    # الجدول — محركا `analysis.diff` و`normalization` كان مفيش لهم طريق من
    # الشاشة. الاتنين في «المزيد» لأن مجموعة سابعة كانت بتوسّع الشريط لـ1046px
    # على لابتوب 1000px. العدد 49.
    assert len(fired) == 49


def test_the_theme_button_changes_the_mode(window) -> None:
    """A real switch, not a message about one."""
    ribbon = window.shell.ribbon
    before = window._theme_name
    ribbon.button("theme").click()
    assert window._theme_name != before
    assert window._theme_name in ("light", "dark")


def test_the_pin_button_turns_the_pinned_columns_off_and_back(window) -> None:
    """The design keeps two columns in sight; the button takes that away and returns it."""
    grid = window.grid
    assert grid.pinned_count == 2
    assert grid.pinned.isHidden() is False
    window.shell.ribbon.button("pin").click()
    assert grid.pinned_count == 0
    assert grid.pinned.isHidden() is True
    window.shell.ribbon.button("pin").click()
    assert grid.pinned_count == 2
    assert grid.pinned.isHidden() is False


def test_the_filter_button_puts_the_cursor_in_the_first_field(window) -> None:
    """Filtering starts where the reader types, not in a dialog."""
    window.shell.ribbon.button("filter").click()
    field = next(iter(window.grid.filter_row.fields().values()))
    assert field.hasFocus() or window.focusWidget() is field


def test_clear_filters_brings_every_row_back(window) -> None:
    """A filter that narrowed the table is undone by the button."""
    grid = window.grid
    whole = grid.model().rowCount()
    field = next(iter(grid.filter_row.fields().values()))
    field.setText("نقص")
    QApplication.instance().processEvents()
    assert grid.model().rowCount() < whole
    window.shell.ribbon.button("clear_filters").click()
    QApplication.instance().processEvents()
    assert grid.model().rowCount() == whole


def test_the_refresh_button_reads_the_table_again(window) -> None:
    """It drops what the view held and counts again, and says so in the status bar."""
    stats = window.grid.model().page_stats()
    before = stats["page_misses"]
    window.shell.ribbon.button("refresh").click()
    assert window.statusBar().currentMessage().startswith("أُعيد تحميل الجدول")
    window.grid.model().row_values(0)
    assert window.grid.model().page_stats()["page_misses"] == before + 1, (
        "the held page was dropped, so the row had to be read again"
    )


def test_the_row_buttons_move_the_table(window) -> None:
    """First and last row are one press away, and the index really moves."""
    grid = window.grid
    window.shell.ribbon.button("bottom").click()
    assert grid.currentIndex().row() == grid.model().rowCount() - 1
    window.shell.ribbon.button("top").click()
    assert grid.verticalScrollBar().value() == 0


def test_the_copy_button_copies_the_chosen_cell(window) -> None:
    """The clipboard holds the value, not a sentence about it."""
    grid = window.grid
    grid.setCurrentIndex(grid.model().index(0, 1))
    window.shell.ribbon.button("copy").click()
    expected = str(grid.model().raw_value(0, 1))
    assert QApplication.clipboard().text() == expected


def test_the_screen_buttons_open_their_screens(window) -> None:
    """Each screen the old tab strip offered is still one press away."""
    shell = window.shell
    assert shell._on_ribbon_command("home_screen") is True
    assert window.tabs.currentWidget() is shell.home
    assert shell._on_ribbon_command("import_screen") is True
    assert window.tabs.currentWidget() is shell.import_screen
    # This window carries no template gallery and no design screen, so those two
    # buttons answer honestly: nothing to open, and nothing opens.
    assert shell._on_ribbon_command("templates_screen") is (shell.templates is not None)
    assert shell._on_ribbon_command("design") is (window.designer_scroll is not None)
    assert shell._on_ribbon_command("pipeline") is (window.pipeline is not None)


def test_the_ribbon_tab_opens_the_data_screen(window) -> None:
    """Choosing البيانات shows the table, so the tab does what a tab does."""
    window.shell.ribbon.set_page("data")
    QApplication.instance().processEvents()
    # الكارت هو اللي في التبويب دلوقتي، والجدول جواه.
    assert window.tabs.currentWidget() is window.data_card
    assert window.data_card.isAncestorOf(window.grid)


def test_the_review_column_comes_back_from_its_button(window) -> None:
    """Hiding a panel and asking for it again is a real change of state."""
    dock = window.shell.notifications_dock
    dock.setVisible(False)
    assert window.shell._on_ribbon_command("review_queue") is True
    assert dock.isVisible() is True


def test_the_import_button_asks_for_a_file(window, monkeypatch) -> None:
    """With no file chosen nothing is loaded, which is what the dialog answers."""
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", staticmethod(lambda *_args, **_kwargs: ("", ""))
    )
    before = window.grid.model().rowCount()
    assert window.shell._on_ribbon_command("import") is None
    assert window.grid.model().rowCount() == before


def test_the_export_button_writes_the_table_to_a_workbook(window, monkeypatch, tmp_path) -> None:
    """The rows on screen become a real .xlsx, and the file can be read back."""
    target = tmp_path / "الجدول.xlsx"
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", staticmethod(lambda *_a, **_k: (str(target), ""))
    )
    window.shell.ribbon.set_page("data")
    window.shell.ribbon.button("export").click()
    assert target.exists()
    assert target.stat().st_size > 0
    book = load_workbook(target, read_only=True)
    sheet = book.worksheets[0]
    rows = list(sheet.iter_rows(values_only=True))
    assert len(rows) >= window.grid.model().rowCount()
    assert "نقص مستندات" in str(rows)
    assert window.statusBar().currentMessage().startswith("صُدّر الجدول")


def test_the_old_tab_strip_is_gone_and_the_tabs_are_not(window) -> None:
    """The ribbon is the strip of tabs now, and every screen is still there."""
    assert window.tabs.tabBar().isVisible() is False
    titles = [window.tabs.tabText(index) for index in range(window.tabs.count())]
    assert "الرئيسية" in titles
    assert "البيانات" in titles


def test_the_ribbon_takes_its_sizes_from_the_tokens(window) -> None:
    """The ribbon's tabs and body are the design's numbers, whatever they are.

    The test reads the design file itself rather than naming 25 and 58: a test
    that repeats a number fails the day the design changes it, and says nothing
    about the widget.
    """
    design = json.loads(
        (Path(b_theme.__file__).parent / "assets" / "theme" / "tokens.final.json").read_text(
            encoding="utf-8"
        )
    )["metrics"]
    ribbon = window.shell.ribbon
    assert ribbon.tab_strip.height() == design["ribbon_tabs_h"]
    assert ribbon.body.height() == design["ribbon_body_h"]
    assert ribbon.height() == design["ribbon_tabs_h"] + design["ribbon_body_h"]


def test_the_tidy_command_has_a_visible_button(window) -> None:
    """«نظّف» مفتاح موجود في الكود، فلازم يبقى له زرار ظاهر مش مدفون.

    العيب اللي الاختبار ده بيمسكه: `clean` كان في خريطة الأوامر ومفيش زرار
    في أي مكان بينده عليه، فحوار التنظيف ما كانش بيتفتح من الشريط خالص.
    """
    from PySide6.QtWidgets import QPushButton  # noqa: PLC0415 - وقت الحاجة

    from omni.branding.catalog import t as translate  # noqa: PLC0415 - وقت الحاجة

    card = window.data_card
    texts = [str(button.text()) for button in card.findChildren(QPushButton)]
    assert translate("shell.ribbon.clean") in texts, texts
    assert "clean" in window.shell.ribbon.buttons(), "المفتاح نفسه اتشال من الشريط"


def test_no_ribbon_button_is_shorter_than_its_text(window) -> None:
    """كل زرار شريط بياخد ارتفاع sizeHint بتاعه.

    الحارس ده اتولد من عيب مرئي: الزرار كان ٤٦px و`sizeHint` بتاعه ٤٩، والفرق
    كان بيقصّ المدّة فوق «آ» ونقطة «خ» في «آخر صف»، فالكلمة كانت بتتقرا
    «أدر صف» على الشاشة. القصّ مش تجميل: حرف بيغيب فيقرا المستخدم كلمة تانية.
    """
    from omni.ui.shell.ribbon import RibbonButton  # noqa: PLC0415 - وقت الحاجة

    ribbon = window.shell.ribbon
    short = [
        (key, button.text(), button.height(), button.sizeHint().height())
        for page in ("home", "data", "analysis", "review", "reports")
        for group in ribbon.groups(page)
        for key, button in group.buttons().items()
        if isinstance(button, RibbonButton) and button.height() < button.sizeHint().height()
    ]
    assert short == []


def test_the_more_menu_names_what_is_inside_it(window) -> None:
    """«المزيد» بيقول بالحرف اللي جواه، والقائمة فضلت في مجموعتها.

    الزرار اللي كان قدام محمد ونزل «المزيد» لازم يفضل معروف بالاسم: القائمة
    بتسمّي أوامرها في التلميح، وما بتنتقلش لمجموعة تانية بين إصدار وإصدار.
    """
    ribbon = window.shell.ribbon
    parked = {"compare_versions": None, "export_all_sheets": None}
    for page in ("home", "data", "analysis", "review", "reports"):
        for group in ribbon.groups(page):
            for menu in getattr(group, "_menus", {}).values():
                inside = menu.buttons()
                for key in list(parked):
                    if key in inside:
                        parked[key] = (menu, group, inside[key].text())
    for key, found in parked.items():
        assert found is not None, f"{key} is not inside any «المزيد» menu"
        menu, group, title = found
        assert title in menu.toolTip(), (key, title, menu.toolTip())
        # نفس المجموعة اللي فيها زراير الجدول: القائمة ما انتقلتش لمجموعة تانية.
        assert "export_report" in group.buttons(), key
