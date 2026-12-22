"""تقسيم التنقّل: القائمة للشاشات، والشريط خمس صفحات، وشريط المراحل مؤشر.

القرار (محمد، 2026-12-22): القائمة اليمين للشاشات اللي مالهاش صفحة في الشريط،
والرئيسية والبيانات والتحليل واللوحات مكانهم الشريط، واللوحات زرار واحد جوه
التحليل، وشريط المراحل مؤشر تقدّم مش مدخل تنقّل. الاختبار ده بيحرس الحاجة اللي
ممكن ترجع بالغلط: عنصر في القائمة بيوصل لشاشة تانية، أو زرار في الشريط مالهوش
فعل، أو شريط المراحل يرجع مدخل تالت.
"""

from __future__ import annotations

import os

import duckdb
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from omni.ui.app import create_app
from omni.ui.grid import DuckTableModel
from omni.ui.shell.b_shell import STEPS, StepLabel
from omni.ui.window import MainWindow

#: القائمة اليمين: الشاشات بس، بالترتيب اللي محمد طلبه.
SIDE_SCREENS: tuple[tuple[str, str], ...] = (
    ("import", "استيراد"),
    ("quality", "فحص الجدول"),
    ("tax", "الضرائب"),
    ("bank", "كشف البنك"),
    ("month_end", "قفل الشهر"),
    ("cross_source", "مقارنة المصادر"),
    ("reviewers", "الخبراء المعتمدون"),
    ("pdf_excel", "PDF → إكسل"),
)

#: الشريط: خمس صفحات، وأسماؤها أسماء محاسب مش أسماء برمجة.
RIBBON_PAGES: tuple[str, ...] = ("home", "data", "analysis", "review", "reports")


@pytest.fixture(scope="module")
def app():
    """One application for the whole module."""
    return create_app([])


@pytest.fixture(scope="module")
def window(app):  # noqa: ARG001 - التطبيق لازم يتعمل قبل النافذة
    """A real window with the shell built, the way the application opens it."""
    connection = duckdb.connect()
    connection.execute("CREATE TABLE t AS SELECT range AS المبلغ FROM range(9)")
    win = MainWindow(DuckTableModel(connection, "t"), dataset_label="اختبار", with_shell=True)
    win.resize(1400, 950)
    win.show()
    for _ in range(12):
        QApplication.processEvents()
    yield win
    win.close()


def test_side_bar_lists_the_screens_and_nothing_else(window) -> None:
    """القائمة فيها الشاشات الثمانية بس: مفيش رئيسية ولا لوحات ولا جداول."""
    labels = [button.text() for button in window.shell.side_nav.buttons.values()]
    assert len(labels) == len(SIDE_SCREENS), labels
    for (key, name), label in zip(SIDE_SCREENS, labels, strict=True):
        assert key in window.shell.side_nav.buttons, key
        assert name in label, (key, label)


def test_every_side_entry_opens_its_own_screen(window) -> None:
    """كل عنصر في القائمة بيفتح الشاشة اللي هو مكتوب عليها، مش غيرها."""
    shell = window.shell
    opened: dict[str, str] = {}
    for key, _ in SIDE_SCREENS:
        assert shell.navigate_side(key) is True, key
        for _ in range(3):
            QApplication.processEvents()
        opened[key] = window.tabs.tabText(window.tabs.currentIndex())
    # مفيش عنصرين بيوصلوا لنفس التاب: ده كان هيبقى عنصر زايد في القائمة.
    assert len(set(opened.values())) == len(SIDE_SCREENS), opened
    assert "PDF → إكسل" in opened["pdf_excel"], opened["pdf_excel"]


def test_ribbon_is_five_pages_with_accountant_names(window) -> None:
    """الشريط خمس صفحات، وأسماء التابات هي أسماء محمد بالحرف."""
    ribbon = window.shell.ribbon
    assert tuple(ribbon.pages()) == RIBBON_PAGES
    titles = [ribbon.page_title(key) for key in RIBBON_PAGES]
    assert titles == ["الرئيسية", "البيانات", "التحليل", "قرارات الصفوف", "القوالب"], titles


def test_no_ribbon_button_without_an_action(window) -> None:
    """كل زرار في الشريط وراه فعل؛ زرار ميت ممنوع."""
    shell = window.shell
    drawn = set(shell.ribbon.buttons())
    wired = set(shell._ribbon_actions())
    assert drawn <= wired, sorted(drawn - wired)


def test_dashboards_is_one_button_inside_analysis(window) -> None:
    """اللوحات زرار واحد جوه صفحة التحليل، وبيفتح شاشة اللوحات فعلًا."""
    shell = window.shell
    shell.ribbon.set_page("analysis")
    labels = [
        button.text()
        for group in shell.ribbon.groups("analysis")
        for button in group.buttons().values()
    ]
    dashboards = [label for label in labels if "اللوحات" in label]
    assert len(dashboards) == 1, labels
    assert shell._on_ribbon_command("dashboard") is True
    for _ in range(3):
        QApplication.processEvents()
    assert window.tabs.currentWidget() is shell.dashboard


def test_steps_bar_is_an_indicator_not_a_door(window) -> None:
    """شريط المراحل مابيوصلش شاشات: مفيش إشارة ضغط، والضغط مايغيّرش الشاشة."""
    shell = window.shell
    assert len(shell.steps.labels) == len(STEPS)
    for label in shell.steps.labels:
        assert isinstance(label, StepLabel)
        assert not hasattr(label, "clicked"), "شريط المراحل رجع مدخل تنقّل"
    shell.navigate_side("bank")
    for _ in range(3):
        QApplication.processEvents()
    before = window.tabs.currentIndex()
    shell.steps.labels[4].mouseReleaseEvent(_click())
    for _ in range(3):
        QApplication.processEvents()
    assert window.tabs.currentIndex() == before


def test_step_marks_the_screen_that_is_in_front(window) -> None:
    """المؤشر بيتبع الشاشة اللي قدام، وبيسيب مكانه في الشاشات اللي مالهاش مرحلة."""
    shell = window.shell
    shell.show_tab(shell.import_screen)
    assert shell.steps.current_step() == 0
    shell.show_tab(shell.analysis)
    assert shell.steps.current_step() == 3
    shell.show_tab(shell.bank)
    assert shell.steps.current_step() == 3, "شاشة مالهاش مرحلة ماغيّرتش المؤشر"


def _click() -> object:
    """A left-button release event, the one a label used to answer."""
    from PySide6.QtCore import QEvent, QPointF, Qt  # noqa: PLC0415 - وقت الحاجة
    from PySide6.QtGui import QMouseEvent  # noqa: PLC0415 - وقت الحاجة

    return QMouseEvent(
        QEvent.Type.MouseButtonRelease,
        QPointF(2.0, 2.0),
        QPointF(2.0, 2.0),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )


def test_every_screen_has_one_visible_way_in(window) -> None:
    """مفيش شاشة يتيمة: كل تاب في الخريطة ليه مدخل ظاهر، والمحرّكات كمان.

    2026-12-22: «كل التابات» اتشال بقرار محمد، فالحارس بقى إن كل شاشة ليها
    مكان واحد واضح: عنصر في القائمة، أو صفحة في الشريط، أو زرار في صفحة
    التحليل («اللوحات» و«المحرّكات»).
    """
    from omni.ui.shell.tab_policy import TABS  # noqa: PLC0415 - وقت الحاجة

    shell = window.shell
    ways: dict[str, set[str]] = {}
    for key, screen in shell._nav_screens().items():
        ways.setdefault(id(screen), set()).add(f"side:{key}")
    for page in shell.ribbon.pages():
        shell.ribbon.set_page(page)
        before = window.tabs.currentIndex()
        shell._on_ribbon_page(page)
        for _ in range(3):
            QApplication.processEvents()
        ways.setdefault(id(window.tabs.currentWidget()), set()).add(f"ribbon:{page}")
        window.tabs.setCurrentIndex(before)
    for key in ("dashboard", "engines"):
        shell._on_ribbon_command(key)
        for _ in range(3):
            QApplication.processEvents()
        ways.setdefault(id(window.tabs.currentWidget()), set()).add(f"button:{key}")

    assert hasattr(shell, "_tab_widgets"), "خريطة التابات اتغيّرت: التست محتاج مراجعة"
    orphans = [key for key in TABS if id(shell._tab_widgets[key]) not in ways]
    assert orphans == [], f"شاشات بلا مدخل ظاهر: {orphans}"
    assert ways.get(id(window.engines)), "«المحرّكات» بلا مدخل ظاهر"


def test_no_all_tabs_menu_anywhere(window) -> None:
    """«كل التابات» خرجت من المنتج: مفيش زرار ولا قائمة اسمها كده."""
    shell = window.shell
    assert not hasattr(shell, "all_tabs_button")
    from PySide6.QtWidgets import QToolButton  # noqa: PLC0415 - وقت الحاجة

    texts = [b.text() for b in window.findChildren(QToolButton)]
    assert "كل التابات" not in texts, texts
