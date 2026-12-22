"""شاشة المراجعة: طابور حقيقي، وقرار له سبب مكتوب، وسجل بيثبت القرار.

الاختبار بيمشي من المسار اللي المستخدم بيمشي فيه: نافذة كاملة، تحميل جدول فيه
خلايا ناقصة، ثم التنقّل للتاب. مش بينادي الشاشة على جنب.
"""

from __future__ import annotations

import os

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel
from omni.ui.shell.review_screen import ReviewScreen

REASON = "الخلية فاضية في المصدر، والفاتورة الأصلية فيها القيمة"


def model() -> DuckTableModel:
    """جدول فيه خليتان ناقصتان ونص فارغ."""
    frame = pd.DataFrame(
        {
            "finding": ["نقص مستندات", None, "   "],
            "amount": [1200.5, 350.0, None],
        }
    )
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


@pytest.fixture
def window():
    """نافذة كاملة بالشِل."""
    win = main_window(model(), dataset_label="مجموعة تجريبية", with_shell=True)
    yield win
    win.close()


def test_the_review_tab_is_its_own_screen(window) -> None:
    shell = window.shell

    assert isinstance(shell.review_screen, ReviewScreen)
    assert shell.review_screen is not shell.dashboard
    assert shell.review_screen is not shell.analysis
    assert shell.review_screen in [
        window.tabs.widget(index) for index in range(window.tabs.count())
    ]


def test_the_queue_comes_from_the_open_table(window) -> None:
    shell = window.shell
    shell._after_load({"dataset": "مجموعة تجريبية", "rows": 3})

    queue = shell.review_screen.queue()
    assert queue, "الطابور فاضي وفي الجدول خلايا ناقصة"
    assert {item[1] for item in queue} <= {"finding", "amount"}
    # «3 بندًا في الطابور» كانت بتنوين النصب على ٣؛ الصيغة الصح «3 بنود في الطابور».
    assert "3 بنود في الطابور" in shell.review_screen.summary()


def test_the_summary_counts_in_their_own_form() -> None:
    """سطر الحصيلة: بند/بندان/بنود/بندًا، وقرار/قراران/قرارات/قرارًا (DF-195)."""
    from omni.branding.counts import count_of  # noqa: PLC0415 - the helper under test

    assert count_of(1, "shell.review.queue", latin=True) == "بند واحد في الطابور"
    assert count_of(2, "shell.review.queue", latin=True) == "بندان في الطابور"
    assert count_of(3, "shell.review.queue", latin=True) == "3 بنود في الطابور"
    assert count_of(11, "shell.review.queue", latin=True) == "11 بندًا في الطابور"
    assert count_of(0, "shell.review.decisions", latin=True) == "صفر قرارات مسجّلة"
    assert count_of(2, "shell.review.decisions", latin=True) == "قراران مسجّلان"


def _pick_first_row(shell) -> None:
    """اختار أول صف في جدول الطابور.

    2026-12-22: الشاشة بقت ترفض القرار من غير صف مختار (كانت بتاخد أول صف
    بصمت، ومحمد داس «قبول» فمااتغيّرش حاجة). الاختبارات اللي بتقرر لازم
    تختار زي المستخدم.
    """
    table = shell.review_screen._table.view
    table.setCurrentIndex(table.model().index(0, 0))


def test_a_rejection_without_a_reason_is_refused(window) -> None:
    """2026-12-22 (قرار محمد): القبول مش محتاج سبب، الرفض بس.

    الاختبار ده كان «أي قرار بلا سبب مرفوض». المنتج اتغيّر: المحاسب بيقبل
    ٨ صفوف من ٨، فإجباره على سبب لكل قبول هو الاحتكاك اللي خلّى الزرار يبان
    ميت. اللي بقى محروس: الرفض بلا سبب مايتمّش ومايتسجّلش.
    """
    shell = window.shell
    shell._after_load({"dataset": "مجموعة تجريبية", "rows": 3})
    before = len(shell.review_screen.queue())

    _pick_first_row(shell)
    assert shell.review_screen.decide(False, "  ") is False
    assert len(shell.review_screen.queue()) == before, "بند اترفض بلا سبب"
    assert shell.review_screen.log() == []


def test_accepting_without_a_reason_goes_through(window) -> None:
    """القبول بلا سبب ينفّذ، والسبب الفاضي بيتكتب «مقبول» في السجل."""
    shell = window.shell
    shell._after_load({"dataset": "مجموعة تجريبية", "rows": 3})
    before = len(shell.review_screen.queue())

    _pick_first_row(shell)
    assert shell.review_screen.decide(True, "  ") is True
    assert len(shell.review_screen.queue()) == before - 1
    assert shell.review_screen.log()[0].reason


def test_accepting_with_a_reason_moves_the_item_and_records_it(window) -> None:
    shell = window.shell
    shell._after_load({"dataset": "مجموعة تجريبية", "rows": 3})
    before = shell.review_screen.queue()

    _pick_first_row(shell)
    assert shell.review_screen.decide(True, REASON) is True
    assert len(shell.review_screen.queue()) == len(before) - 1
    decision = shell.review_screen.log()[0]
    assert decision.accepted is True
    assert decision.reason == REASON
    assert decision.column == before[0][1]
    assert decision.decided_at


def test_rejecting_records_the_reason_too(window) -> None:
    shell = window.shell
    shell._after_load({"dataset": "مجموعة تجريبية", "rows": 3})

    _pick_first_row(shell)
    assert shell.review_screen.decide(False, REASON) is True
    assert shell.review_screen.log()[0].accepted is False
    assert "رُفض" in shell.review_screen.log()[0].line()


def test_the_queue_empties_and_stays_empty_when_the_table_is_clean(window) -> None:
    shell = window.shell
    frame = pd.DataFrame({"finding": ["سليم", "سليم"], "amount": [10.0, 20.0]})
    connection = duckdb.connect()
    connection.register("clean", frame)
    shell.review_screen.set_model(DuckTableModel(connection, "clean"))

    assert shell.review_screen.queue() == []
    assert shell.review_screen.decide(True, REASON) is False


def test_a_decision_on_the_screen_leaves_the_old_dock_too(window) -> None:
    shell = window.shell
    shell._after_load({"dataset": "مجموعة تجريبية", "rows": 3})
    before = window.review.count()

    _pick_first_row(shell)
    assert shell.review_screen.decide(True, REASON) is True
    assert window.review.count() == before - 1, "البند فضل في الطابور القديم بعد قرار الشاشة"


def test_the_nav_lights_the_screen_in_front_not_the_home_entry(window) -> None:
    shell = window.shell

    shell.show_tab(shell.assurance)
    assert shell.side_nav.current() == "quality", "الفحص مش مضوّي على «فحص الجدول»"
    # 2026-12-22: «الجداول والتحليل» و«الرئيسية» طلعوا من القائمة بقرار محمد
    # (مكانهم الشريط)، فالشاشة اللي مالهاش عنصر في القائمة مابتضيء عنصر غلط:
    # بتسيب القائمة من غير تحديد. المنتج اتغيّر، والحارس بقى على الحالتين.
    shell.show_tab(shell.analysis)
    assert shell.side_nav.current() == "", "التحليل مضوّي عنصر في القائمة ومكانه الشريط"
    shell.show_tab(shell.home)
    assert shell.side_nav.current() == "", "الرئيسية مضوّية عنصر في القائمة ومكانها الشريط"


def test_the_reason_line_names_the_reason_once(window) -> None:
    """سطر السبب بيكتب «مبلغ شاذ» مرة واحدة، مش مرة في العنوان ومرة في الجملة."""
    shell = window.shell
    frame = pd.DataFrame(
        {
            "المبلغ": [10.0, 10.0, 10.0, 10.0, 10.0, 500.0],
            "الحساب": ["أ", "ب", "ج", "د", "هـ", "و"],
        }
    )
    connection = duckdb.connect()
    connection.register("shaz", frame)
    shell.review_screen.set_model(DuckTableModel(connection, "shaz"))

    table = shell.review_screen._table
    cells = [str(value) for row in table._data for value in row.values()]
    reasons = [cell for cell in cells if "مبلغ شاذ" in cell]
    assert reasons, "الطابور مالقاش المبلغ الشاذ أصلًا"
    for reason in reasons:
        assert reason.count("مبلغ شاذ") == 1, reason
