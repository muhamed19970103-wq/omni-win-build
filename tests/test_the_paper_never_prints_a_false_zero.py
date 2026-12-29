"""الورق ما يطبعش صفر مكان رقم مش صفر (DF-80).

القاعدة مكتوبة في `src/omni/format/numbers.py`: «الرقم ما يتقرّبش لصفر».
الشاشة كانت بتلتزم بيها، والورق لأ: قيمة 0.0000001 كانت بتطلع `0.000000` على
الورق و`0.0000001` على الشاشة — نفس التقرير يقول رقمين لنفس الخانة، وواحد
منهم كدبة. الحارس هنا على مسار الورق نفسه (`_prepare` في `word.py`)، مش على
المُنسّق لوحده.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from omni.reporting.model import NumberCell, Table
from omni.reporting.provenance import ProvenanceRef
from omni.reporting.word import _prepare

REF = ProvenanceRef("src", "statement.csv", "a" * 64)


def _paper(value: str) -> str:
    cell = NumberCell("قيمة", "value", Decimal(value), "", REF)
    table = Table("جدول", "table", ("قيمة",), ("value",), ((cell,),))
    return _prepare(table, "ar").rows[0][0]


@pytest.mark.parametrize("value", ["0.0000001", "0.00000049", "0.0000005"])
def test_a_value_below_the_column_cap_is_not_printed_as_zero(value: str) -> None:
    """أصغر من ست خانات: بيتكتب بقيمته، مش صفر ولا شرطة."""
    printed = _paper(value)
    assert printed.strip("()") != "0.000000", f"{value} طبع {printed!r}"
    assert Decimal(printed.replace(",", "")) != 0, f"{value} طبع {printed!r}"


def test_the_printed_value_keeps_its_first_significant_digit() -> None:
    """الخانة الأولى المعتبرة موجودة: 0.0000001 مش 0.000000 ولا 0.000001."""
    assert _paper("0.0000001") == "0.0000001"


def test_an_ordinary_number_is_unaffected() -> None:
    """الطرف التاني: رقم عادي لسه بخانتين وبيتجمّع بفاصلة آلاف."""
    assert _paper("1234.5") == "1,234.50"
