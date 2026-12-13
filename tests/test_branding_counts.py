"""صياغة العدّ بالعربي: المفرد والمثنى والجمع، والأرقام اللاتينية.

الكلمة دي بتظهر لمحمد في سطر الحصيلة، فـ«3 فترة» عيب مش تفصيلة.
"""

from __future__ import annotations

import pytest

from omni.branding.catalog import CatalogError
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
