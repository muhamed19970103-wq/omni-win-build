"""كشف فيه مبلغ `NaN` أو `inf` بيترفض عند القراءة، مش عند العرض (DF-243).

`Decimal("NaN")` و`Decimal("inf")` بيعدّوا من غير استثناء في بايثون، فالقارئ كان
بيسيبهم يدخلوا. الرقم الغير منتهي بيفضل يمشي في الحساب، وأول حاجة بتمسكه هي
الخانة على الشاشة (`format_amount` بترجّع شرطة) — يعني البرنامج بيقول «القيمة
مش موجودة» وهو اللي قبِلها. الرفض مكانه الاستيراد، زي «1500,00».
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from omni.fiscal.money import MoneyError, as_decimal
from omni.readers.bank import ReaderError, _amount

NON_FINITE = ("NaN", "nan", "sNaN", "inf", "-Infinity", "Infinity")


@pytest.mark.parametrize("text", NON_FINITE)
def test_a_statement_amount_that_is_not_finite_is_refused(text: str) -> None:
    """`_amount` بيرفض الرقم الغير منتهي بالكود، مش بيرجّعه."""
    with pytest.raises(ReaderError) as raised:
        _amount(text, comma_decimal=False, context={"field": "TRNAMT"})
    assert raised.value.code == "OMNI-RDR-054"


@pytest.mark.parametrize("text", ("12.50", "0", "-1500.00", "1500.00"))
def test_a_real_amount_still_parses(text: str) -> None:
    """الطرف التاني: الأرقام الحقيقية زي ما هي."""
    assert _amount(text, comma_decimal=False, context={}) == Decimal(text)


def test_the_stored_money_reader_refuses_a_non_finite_value() -> None:
    """`as_decimal` كمان: القيمة الغير منتهية مش مبلغ، سواء جاية كنص أو Decimal."""
    for value in (Decimal("NaN"), Decimal("inf"), Decimal("-Infinity"), "nan", "inf"):
        with pytest.raises(MoneyError):
            as_decimal(value)


def test_a_statement_file_with_nan_is_refused_at_import(tmp_path) -> None:
    """من الملف نفسه: OFX فيه `NaN` في TRNAMT بيترفض، مش بيوصل لصف بحساب."""
    path = tmp_path / "nan.ofx"
    path.write_text(
        """OFXHEADER:100
DATA:OFXSGML
VERSION:102

<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS>
<CURDEF>EGP
<BANKACCTFROM><BANKID>001</BANKID><ACCTID>1234567890</ACCTID></BANKACCTFROM>
<BANKTRANLIST><DTSTART>20260101</DTSTART><DTEND>20260131</DTEND>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20260105<TRNAMT>NaN<FITID>1</FITID><NAME>سحب</NAME></STMTTRN>
</BANKTRANLIST>
<LEDGERBAL><BALAMT>100.00</BALAMT><DTASOF>20260131</DTASOF></LEDGERBAL>
</STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>
""",
        encoding="utf-8",
    )
    from omni.readers.bank import read_statement_file

    with pytest.raises(ReaderError) as raised:
        read_statement_file(path)
    assert raised.value.code == "OMNI-RDR-054"
