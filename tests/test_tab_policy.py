"""سياسة التابات: مفيش تاب بيتشال، والملف هو اللي يرتّب.

الحارس الأساسي هنا: لكل نوع — بعد ترتيب الشاشات — مجموع اللي موصّل من
الشريط ومن «المزيد» لازم يساوي التسعة كلهم. والضابط السالب: نوع بيلم كل
حاجة في «المزيد» لازم يفضل موصّل للتسعة.
"""

from __future__ import annotations

import os

import pytest

from omni.analysis.content_kind import ContentKind
from omni.ui.shell.tab_policy import (
    TAB_NEEDS,
    TABS,
    all_tabs_label,
    content_kind_label,
    layout_for,
    layout_for_choice,
    tabs_by_zone,
    zone_for,
)

KINDS: tuple[ContentKind, ...] = ("accounting", "engineering", "text", "text_numbers", "unsure")


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_still_reaches_all_nine_tabs(kind: ContentKind) -> None:
    """بعد ترتيب الشاشات، التسعة كلهم موصّلين — من الشريط أو من «المزيد»."""
    layout = layout_for(kind)
    assert set(layout.reachable) == set(TABS)
    assert len(layout.reachable) == len(TABS)


@pytest.mark.parametrize("kind", KINDS)
def test_the_default_tab_is_a_real_tab(kind: ContentKind) -> None:
    """التاب اللي بيفتح لازم يكون واحد من التسعة."""
    layout = layout_for(kind)
    assert layout.default in TABS
    assert layout.default in layout.reachable


@pytest.mark.parametrize("kind", KINDS)
def test_primary_tabs_come_first_in_the_order(kind: ContentKind) -> None:
    """الأساسية في أول الشريط بالترتيب المعلن، والباقي بعدها."""
    layout = layout_for(kind)
    assert layout.order[: len(layout.primary)] == layout.primary
    assert set(layout.order) == set(TABS)


def test_a_kind_that_parks_everything_still_reaches_all_nine() -> None:
    """الضابط السالب: لو نوع لمّ كل حاجة في «المزيد»، التسعة يفضلوا موصّلين."""
    layout = layout_for("unsure")
    assert layout.parked == tuple(tab for tab in TABS if tab not in layout.primary)
    assert set(layout.reachable) == set(TABS)


def test_the_unsure_kind_keeps_every_tab_primary() -> None:
    """«مش متأكد» = زي النهاردة بالحرف: مفيش تاب بيتلم."""
    layout = layout_for("unsure")
    assert layout.primary == TABS
    assert layout.parked == ()


def test_each_kind_has_its_own_default() -> None:
    """الافتراضي بيتغيّر مع النوع: المحاسبي بيفتح على المراجعة مش على التحليل."""
    assert layout_for("accounting").default == "review"
    assert layout_for("engineering").default == "analysis"


def test_a_choice_overrides_an_unsure_classification() -> None:
    """اختيار محمد بضغطة بيغيّر الترتيب حتى لو التصنيف كان «مش متأكد»."""
    assert layout_for_choice("accounting").default == "review"
    assert layout_for_choice(None).kind == "unsure"


@pytest.mark.parametrize("kind", KINDS)
def test_the_type_is_written_next_to_the_file_bar(kind: ContentKind) -> None:
    """النوع مكتوب دايمًا — مش لما التصنيف يفشل بس."""
    layout = layout_for(kind)
    # الشيب بقى من الكتالوج (نفس النص، مصدره واحد): اللي بنقارنه هو النص
    # اللي الشاشة بتعرضه فعلًا، مش قاموس عربي جوه الكود.
    assert layout.chip == f"الملف ده: {content_kind_label(kind)}"


def test_the_all_tabs_button_has_one_name() -> None:
    """اسم زرار «كل التابات» واحد في كل الأنواع."""
    # اسم الزرار من الكتالوج؛ التست بيثبت النص العربي اللي محمد بيشوفه.
    assert all_tabs_label() == "كل التابات"


def test_every_tab_has_exactly_one_zone() -> None:
    """خريطة التابات: التسعة كلهم لهم منطقة، ومفيش تاب في الخريطة مش موجود."""
    from omni.ui.shell.tab_policy import zone_problems  # noqa: PLC0415

    assert zone_problems() == []
    assert set(TAB_NEEDS) == set(TABS)


def test_zones_split_the_same_nine_tabs_for_every_kind() -> None:
    """أي نوع: التلات مناطق بيلمّوا التسعة بلا زيادة ولا نقصان."""
    from omni.ui.shell.tab_policy import layout_for  # noqa: PLC0415

    for kind in ("accounting", "engineering", "text", "text_numbers", "unsure"):
        grouped = tabs_by_zone(layout_for(kind).order)
        together = [tab for tabs in grouped.values() for tab in tabs]
        assert sorted(together) == sorted(TABS), kind


def test_a_tab_that_reads_the_file_is_never_a_tool() -> None:
    """الضابط السالب: «التحليل» بيقرا الملف، فمش أداة ولا خطوة بتغذّي."""
    assert zone_for("analysis") == "file"
    assert zone_for("bank") == "feed"
    assert zone_for("reviewers") == "tool"


def test_the_menu_groups_tabs_and_says_when_a_file_is_needed() -> None:
    """«كل التابات» بتتعرض بثلاث مناطق، و«محتاج ملف» بتظهر قبل أي استيراد."""
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QMenu  # noqa: PLC0415

    from omni.ui.app import create_app  # noqa: PLC0415
    from omni.ui.shell.controller import Shell  # noqa: PLC0415

    _app = QApplication.instance() or create_app([])
    shell = Shell.__new__(Shell)
    menu = QMenu()

    class _Button:
        """زرار «كل التابات» بلا واجهة: القائمة اللي الدالة بتبنيها هي المهمة."""

        def menu(self) -> QMenu:
            return menu

        def set_menu(self, _menu: QMenu) -> None:
            return None

    button = _Button()
    shell.all_tabs_button = button
    shell._loaded_file_name = ""
    count = Shell._rebuild_all_tabs_menu(shell)
    # 9: «PDF → إكسل» موجود في `TABS` بس **مخفي** — `PDF_TO_EXCEL_ENABLED = False`
    # (0.1.18)، فالقائمة مبتعرضهوش. لما الفلاج يتفتح العدد يبقى 10.
    assert count == 9
    titles = [action.text() for action in menu.actions() if not action.isSeparator()]
    assert any("محتاج ملف" in title for title in titles)
    headers = [action.text() for action in menu.actions() if not action.isEnabled()]
    assert headers == ["على الملف المفتوح", "بتغذّي الملف", "أدوات"]
