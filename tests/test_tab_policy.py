"""سياسة التابات: مفيش تاب بيتشال، والملف هو اللي يرتّب.

الحارس الأساسي هنا: لكل نوع — بعد ترتيب الشاشات — مجموع اللي موصّل من
الشريط ومن «المزيد» لازم يساوي التسعة كلهم. والضابط السالب: نوع بيلم كل
حاجة في «المزيد» لازم يفضل موصّل للتسعة.
"""

from __future__ import annotations

import pytest

from omni.analysis.content_kind import ContentKind
from omni.ui.shell.tab_policy import (
    ALL_TABS_LABEL,
    KIND_LABELS,
    TABS,
    layout_for,
    layout_for_choice,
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
    assert layout.chip == f"الملف ده: {KIND_LABELS[kind]}"


def test_the_all_tabs_button_has_one_name() -> None:
    """اسم زرار «كل التابات» واحد في كل الأنواع."""
    assert ALL_TABS_LABEL == "كل التابات"
