"""«كل التابات» والشيب: كل شاشة موصّلة، والنوع مكتوب، والترتيب بيتغيّر.

الحارس الأساسي: الشاشتين اللي كانوا مقطوعين (البنك والإهلاك) لازم يتفتحوا من
«كل التابات»، والتسعة كلهم موجودين في القائمة بعد أي ترتيب.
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
from omni.ui.shell.tab_policy import TABS


def _model() -> DuckTableModel:
    """جدول صغير يكفي إن الشِل يشتغل عليه."""
    frame = pd.DataFrame({"account": ["الصندوق", "البنك"], "debit": [1200.5, 350.0]})
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للموديول كله."""
    return create_app([])


@pytest.fixture
def shell():
    """شِل مبني على نافذة حقيقية."""
    window = main_window(_model(), dataset_label="مجموعة تجريبية", with_shell=True)
    yield window.shell
    window.close()


def _screen_titles(shell) -> list[str]:
    """عناوين الشاشات في «كل التابات» بترتيبها، من غير علامات المناطق.

    القائمة بقت مقسومة على مناطق (على الملف · بتغذّي الملف · أدوات)، وعلامات
    التقسيم مفصولة عن العناوين؛ التست بيسأل عن ترتيب الشاشات نفسها.
    """
    return [
        action.text().split(" — ")[0]
        for action in shell.all_tabs_button.menu().actions()
        if action.isEnabled() and not action.isSeparator()
    ]


def test_the_menu_order_follows_the_kind(shell) -> None:
    """«كل التابات» نفسه بيرتّب على النوع: المحاسبي بيبدأ بالمراجعة."""
    shell.apply_content_kind("accounting")
    first = _screen_titles(shell)[0]
    assert first == shell._tabs.tabText(shell._tabs.indexOf(shell._tab_widgets["review"]))
    shell.apply_content_kind("engineering")
    second = _screen_titles(shell)[0]
    assert second == shell._tabs.tabText(shell._tabs.indexOf(shell._tab_widgets["analysis"]))
    assert first != second


def test_the_all_tabs_button_lists_every_screen(shell) -> None:
    """«كل التابات» بيسرد التسعة — مش اللي على الشريط بس."""
    titles = _screen_titles(shell)
    assert len(titles) == len(TABS)
    assert len(set(titles)) == len(TABS)


def test_the_two_screens_that_had_no_route_open_from_the_button(shell) -> None:
    """البنك والإهلاك: كانوا مبنيين وبلا طريق، ودلوقتي بيفتحوا."""
    assert shell.open_screen("bank") is True
    assert shell.open_screen("month_end") is True


def test_the_kind_is_written_next_to_the_file_bar(shell) -> None:
    """النوع مكتوب دايمًا، مش لما التصنيف يفشل بس."""
    assert shell.kind_chip.text() == "الملف ده: مش متأكد"
    shell.apply_content_kind("accounting")
    assert shell.kind_chip.text() == "الملف ده: محاسبي"


def test_ordering_never_drops_a_tab(shell) -> None:
    """بعد ترتيب أي نوع، التسعة كلهم لسه في الشريط."""
    before = {shell._tabs.tabText(index) for index in range(shell._tabs.count())}
    shell.apply_content_kind("accounting")
    after = {shell._tabs.tabText(index) for index in range(shell._tabs.count())}
    assert after == before


def test_the_accounting_layout_puts_review_first(shell) -> None:
    """ورقة حسابات: المراجعة تبقى أول شاشة في الشريط، والافتراضي هو هي."""
    shell.apply_content_kind("accounting")
    assert shell._content_layout.default == "review"
    assert shell.open_screen(shell._content_layout.default) is True


def test_a_choice_from_the_chip_changes_the_order(shell) -> None:
    """اختيار النوع من الشيب بيرتّب الشاشات على طول."""
    shell.apply_content_kind("engineering")
    assert shell._content_layout.kind == "engineering"
    assert shell.kind_chip.text() == "الملف ده: هندسي"
