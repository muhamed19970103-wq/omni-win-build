"""اصطلاح الفواصل: قاعدة واحدة، في مكان واحد، ومغطّاة بالتستات.

قرار main agent (١٦ ديسمبر ٢٠٢٦): في سياق مكتب مصري **الفاصلة آلاف والنقطة عشرية**
(`1,234.56`) وده الافتراضي اللي مش بيتسأل عنه المستخدم. الملف الأوروبي
(`1.234,56`) بيتعرف من الملف نفسه، والملف اللي بيخلط النمطين بيتقرا إنجليزي
**ومعه تحذير**.

القاعدة نفسها في `omni/normalization/numbers.py` (`NumberFormat`,
`detect_number_format`, `decimal_hint_for`)، والتست ده بيقيس النتيجة النهائية على
الشكل اللي بيتقرا فعلًا — مش وجود الدالة.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from omni.normalization.numbers import (
    DEFAULT_NUMBER_FORMAT,
    NumberFormat,
    decimal_hint_for,
    detect_number_format,
    parse_decimal,
)


def _read(text: str, *, tokens: list[str] | None = None) -> Decimal | None:
    """القيمة اللي الملف بيقراها، بعد ما الشكل يتقرر من الملف نفسه."""
    number_format, _ = detect_number_format(tokens if tokens is not None else [text])
    return parse_decimal(text, decimal_hint=decimal_hint_for(number_format))


def test_the_default_is_the_egyptian_office_convention() -> None:
    assert DEFAULT_NUMBER_FORMAT is NumberFormat.ENGLISH
    assert decimal_hint_for(NumberFormat.ENGLISH) == "."
    assert decimal_hint_for(NumberFormat.EUROPEAN) == ","


def test_a_bare_thousands_comma_is_a_thousand() -> None:
    assert _read("1,234") == Decimal("1234")


def test_a_thousands_comma_with_a_decimal_dot() -> None:
    assert _read("1,234.56") == Decimal("1234.56")


def test_a_consistent_european_file_reads_european() -> None:
    tokens = ["1.234,56", "2.500,00", "12.345,00"]
    assert detect_number_format(tokens)[0] is NumberFormat.EUROPEAN
    assert _read("1.234,56", tokens=tokens) == Decimal("1234.56")


def test_a_mixed_file_reads_english_and_says_so() -> None:
    tokens = ["1,234.56", "2.500,00"]
    number_format, warning = detect_number_format(tokens)

    assert number_format is NumberFormat.ENGLISH
    assert warning, "ملف مختلط لازم يجي معاه تحذير"
    assert "1,234.56" in warning
    assert _read("1,234.56", tokens=tokens) == Decimal("1234.56")


def test_a_file_with_no_numbers_gets_the_default_and_no_warning() -> None:
    assert detect_number_format([]) == (DEFAULT_NUMBER_FORMAT, "")


def test_the_arabic_separators_read_the_same_way() -> None:
    # «١,٢٣٤.٥٦» بأرقام عربية شرقية وفواصل إنجليزية
    assert _read("١,٢٣٤.٥٦") == Decimal("1234.56")
    # «١٫٢٣٤٬٥٦» بالفاصلة العشرية والآلاف العربيتين
    assert _read("١٫٢٣٤٬٥٦", tokens=["١٫٢٣٤٬٥٦"]) == Decimal("1234.56")


@pytest.mark.parametrize("text", ["1,234", "1,234.56"])
def test_an_english_file_never_reads_a_comma_as_a_decimal(text: str) -> None:
    number_format, warning = detect_number_format([text])
    assert number_format is NumberFormat.ENGLISH
    assert warning == ""
