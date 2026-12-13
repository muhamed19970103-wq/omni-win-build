"""صياغة العدّ بالعربي: المفرد والمثنى والجمع، والأرقام اللاتينية.

الكلمة دي بتظهر لمحمد في سطر الحصيلة، فـ«3 فترة» عيب مش تفصيلة.
"""

from __future__ import annotations

import pytest

from omni.branding.catalog import CatalogError, t
from omni.branding.counts import count_of
from omni.format.numbers import numerals, set_numerals, to_numerals

KEY = "shell.assurance.vat.periods"

#: المتوقع لكل عدد. الأرقام لاتينية زي باقي البرنامج (`NUMERALS = "latin"`).
EXPECTED = {
    1: "فترة واحدة",
    2: "فترتين",
    3: "3 فترات",
    10: "10 فترات",
    11: "11 فترة",
    99: "99 فترة",
    100: "100 فترة",
    101: "101 فترة",
    103: "103 فترات",
}


@pytest.mark.parametrize(("number", "expected"), sorted(EXPECTED.items()))
def test_every_count_takes_its_own_form(number: int, expected: str) -> None:
    """من 1 لـ103: كل عدد بصيغته، وبأرقام لاتينية."""
    assert count_of(number, KEY) == expected


#: الحالات اللي الصفر والمئات بيتحسبوا فيها على الاسم، مش على تنوين النصب.
HUNDREDS = {
    ("shell.project.rows", 0): "صفر صفوف",
    ("shell.project.rows", 100): "100 صف",
    ("shell.project.rows", 101): "101 صف",
    ("shell.project.rows", 102): "102 صف",
    ("shell.project.rows", 103): "103 صفوف",
    ("shell.project.rows", 200): "200 صف",
    ("shell.assurance.noun.rule", 0): "صفر قواعد",
    ("shell.assurance.noun.rule", 100): "100 قاعدة",
    ("shell.assurance.noun.error", 200): "200 خطأ",
}


@pytest.mark.parametrize(("key", "number"), sorted(HUNDREDS))
def test_zero_and_the_hundreds_take_the_noun(key: str, number: int) -> None:
    """«0 صفًا» و«100 صفًا» غلط: الصفر بياخد الجمع، والمئات بتاخد المفرد بلا تنوين."""
    assert count_of(number, key, latin=True) == HUNDREDS[(key, number)]


#: الجمل اللي بيتبني فيها عدّ فوق اسم، والعبارة الصح لكل عدد (DF-197..DF-201).
SENTENCES = {
    (
        "shell.depreciation.clean",
        "assets",
        "shell.depreciation.assets",
        1,
    ): "السجل مطابق للجدول المحسوب: أصل واحد، مفيش فروق.",
    (
        "shell.depreciation.clean",
        "assets",
        "shell.depreciation.assets",
        2,
    ): "السجل مطابق للجدول المحسوب: أصلان، مفيش فروق.",
    (
        "shell.depreciation.clean",
        "assets",
        "shell.depreciation.assets",
        3,
    ): "السجل مطابق للجدول المحسوب: 3 أصول، مفيش فروق.",
    (
        "shell.depreciation.clean",
        "assets",
        "shell.depreciation.assets",
        11,
    ): "السجل مطابق للجدول المحسوب: 11 أصلًا، مفيش فروق.",
    (
        "shell.assurance.clean",
        "roles",
        "shell.assurance.noun.roles",
        1,
    ): "الفحص تم، مفيش ملاحظات على الجدول المفتوح (قرأ دور واحد).",
    (
        "shell.assurance.clean",
        "roles",
        "shell.assurance.noun.roles",
        11,
    ): "الفحص تم، مفيش ملاحظات على الجدول المفتوح (قرأ 11 دورًا).",
    ("shell.controller.loaded", "rows", "shell.project.rows", 3): "تم فتح sales.xlsx — 3 صفوف",
}


@pytest.mark.parametrize(("template", "slot", "family", "number"), sorted(SENTENCES))
def test_a_sentence_carries_the_counted_noun_in_its_own_form(
    template: str, slot: str, family: str, number: int
) -> None:
    """الجملة كاملة، مش العبارة لوحدها: القالب لازم ياخد العبارة المتكوّنة.

    «3 أصل» و«3 صفًا» و«قرأ 1 أدوار» كانوا بيطلعوا على الشاشة قبل كده.
    """
    filled = {"name": "sales.xlsx"} if template == "shell.controller.loaded" else {}
    rendered = t(template, **{slot: count_of(number, family, latin=True)}, **filled)
    assert rendered == SENTENCES[(template, slot, family, number)]


def test_the_accruals_sentence_counts_both_of_its_nouns() -> None:
    """«3 مصروف، 2 استحقاق» ← «3 مصروفات، استحقاقان» (DF-198)."""
    rendered = t(
        "shell.accruals.clean",
        expenses=count_of(3, "shell.accruals.expenses", latin=True),
        accruals=count_of(2, "shell.accruals.items", latin=True),
    )
    assert rendered == "كل مصروف مغطّى وكل استحقاق اتعكس: 3 مصروفات، استحقاقان."


def test_the_chart_cap_notice_counts_its_categories() -> None:
    """«3 فئة» و«11 فئة» ← «3 فئات» و«11 فئة» (DF-200)."""
    rendered = t(
        "viz.cap.notice",
        hidden=count_of(3, "viz.noun.categories", latin=True),
        total="1,200",
        categories=count_of(11, "viz.noun.categories", latin=True),
        limit=count_of(8, "viz.noun.categories", latin=True),
    )
    assert rendered.startswith("اتجمّعت 3 فئات في عمود «الباقي»: الإجمالي 1,200 عبر 11 فئة")
    assert "والحد 8 فئات في الرسم الواحد" in rendered


def test_digits_follow_the_one_numeral_switch() -> None:
    """الرقم في الشاشة بيتبع `NUMERALS`: لاتيني دلوقتي، والعربي بيتفعّل بمفتاحه."""
    assert to_numerals(0) == "0"
    assert to_numerals(1234) == "1234"
    previous = numerals()
    try:
        set_numerals("arabic")
        assert to_numerals(1234) == "١٢٣٤"
    finally:
        set_numerals(previous)


def test_the_printed_switch_writes_the_count_in_arabic_indic() -> None:
    """نفس الصيغة على مفتاح العربي: التقرير المطبوع بياخد `٣`، والواجهة `3`.

    المفتاح واحد (`NUMERALS`)، فالاختبار بيقفل الحالتين مع بعض: لو حد ثبّت
    اللاتيني جوه `count_of` نفسه، الحالة التانية بتفشل.
    """
    previous = numerals()
    try:
        set_numerals("arabic")
        assert count_of(3, KEY) == "\u0663 فترات"
        assert count_of(103, KEY) == "\u0661\u0660\u0663 فترات"
    finally:
        set_numerals(previous)


def test_a_missing_form_raises_instead_of_printing_a_placeholder() -> None:
    """مفتاح ناقص بيوقف، مش بيطبع `{count}` على الشاشة."""
    with pytest.raises(CatalogError):
        count_of(5, "shell.assurance.vat.no_such_noun")


def test_zero_uses_the_plain_word_when_the_family_carries_one() -> None:
    """«3 نتائج · 0 خطأ» بيتقري زي عطل عدّاد: العائلة اللي عندها `none` بتستخدمه (DF-220)."""
    assert count_of(0, "shell.assurance.noun.error", latin=True) == "بلا أخطاء"
    assert count_of(0, "shell.assurance.noun.warning", latin=True) == "بلا تحذيرات"
    assert count_of(0, "shell.assurance.noun.note", latin=True) == "بلا ملاحظات"


def test_zero_without_a_none_form_keeps_the_word_it_had() -> None:
    """العائلات اللي ماعندهاش `none` مابتتغيرش: «صفر أدوار» مش مفتاح ناقص."""
    assert count_of(0, "shell.assurance.noun.roles", latin=True) == "صفر أدوار"
    assert count_of(0, KEY, latin=True) == "صفر فترات"
