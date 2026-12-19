"""نوع محتوى الجدول: الإشارات بتتفق → النوع يتقال، وما تتفقش → «مش متأكد».

التستات دي بتقيس السلوك اللي الشاشة بتعتمد عليه: النوع، والثقة، والتفسير.
والحدود اللي في الكود (MIN_CONFIDENCE وMIN_LEAD) بتتعاد من النتيجة نفسها،
فمفيش رقم مكتوب في التست بيد بإيد.
"""

from __future__ import annotations

import polars as pl

from omni.analysis.content_kind import (
    MIN_CONFIDENCE,
    MIN_LEAD,
    Classification,
    classify_frame,
)


def _accounting() -> pl.DataFrame:
    """ورقة حسابية: أعمدة محاسبية ومبالغ بعشريتين."""
    return pl.DataFrame(
        {
            "رقم القيد": ["1", "2", "3", "4"],
            "الحساب": ["الصندوق", "البنك", "العملاء", "الموردون"],
            "مدين": ["1,250.00", "3,400.00", "0.00", "780.50"],
            "دائن": ["0.00", "0.00", "1,250.00", "780.50"],
            "الرصيد": ["1,250.00", "3,400.00", "1,250.00", "0.00"],
        }
    )


def _engineering() -> pl.DataFrame:
    """ورقة قياس فني: أقطار وسماكات ووحدات."""
    return pl.DataFrame(
        {
            "القطر": ["12 مم", "16 مم", "20 مم", "25 مم"],
            "السماكة": ["2 مم", "2.5 مم", "3 مم", "3 مم"],
            "الطول": ["6000 مم", "6000 مم", "12000 مم", "12000 مم"],
            "الوزن": ["0.89 كجم", "1.58 كجم", "2.47 كجم", "3.85 كجم"],
            "المادة": ["حديد", "حديد", "حديد", "حديد"],
        }
    )


def _text_only() -> pl.DataFrame:
    """ورقة كلام بس."""
    return pl.DataFrame(
        {
            "البند": ["ملاحظة أولى", "ملاحظة تانية", "ملاحظة تالتة"],
            "الوصف": ["كلام طويل بلا أرقام", "كلام تاني", "كلام تالت"],
        }
    )


def _text_and_numbers() -> pl.DataFrame:
    """ورقة فيها كلام وأرقام مع بعض، بلا كلمات محاسبية."""
    return pl.DataFrame(
        {
            "الاسم": ["أحمد", "منى", "سامي"],
            "العمر": ["34", "28", "41"],
            "المدينة": ["القاهرة", "الجيزة", "أسوان"],
        }
    )


def _decided(result: Classification) -> None:
    """النوع اللي اتقال لازم يعدّي الحدود اللي الكود بيعلنها."""
    assert result.kind != "unsure"
    assert result.confidence >= MIN_CONFIDENCE
    total = sum(result.scores.values())
    best = result.scores[result.kind]
    runner = max(value for name, value in result.scores.items() if name != result.kind)
    assert (best - runner) / total >= MIN_LEAD


def test_an_accounting_sheet_is_called_accounting() -> None:
    """أعمدة مدين/دائن/رصيد ومبالغ بعشريتين = محاسبي."""
    result = classify_frame(_accounting())
    assert result.kind == "accounting"
    _decided(result)
    assert any("محاسب" in line for line in result.evidence)


def test_an_engineering_sheet_is_called_engineering() -> None:
    """أقطار وسماكات ووحدات مم/كجم = هندسي."""
    result = classify_frame(_engineering())
    assert result.kind == "engineering"
    _decided(result)
    assert any("قياس" in line for line in result.evidence)


def test_a_sheet_of_words_is_called_text() -> None:
    """كله نص ومفيش أرقام = نص."""
    result = classify_frame(_text_only())
    assert result.kind == "text"
    _decided(result)


def test_a_sheet_of_words_and_numbers_says_so() -> None:
    """نص وأرقام مع بعض = نص وأرقام، مش محاسبي."""
    result = classify_frame(_text_and_numbers())
    assert result.kind == "text_numbers"
    _decided(result)


def test_words_alone_are_never_called_accounting() -> None:
    """الضابط السالب: ورقة كلام بس مايتقالش عليها محاسبي مهما كان."""
    result = classify_frame(_text_only())
    assert result.kind != "accounting"


def test_an_ambiguous_sheet_stays_unsure() -> None:
    """إشارات متعارضة = «مش متأكد»، ومفيش نوع مخترع."""
    frame = pl.DataFrame(
        {
            "البند": ["صنف", "صنف تاني"],
            "مدين": ["100.00", "200.00"],
            "القطر": ["12 مم", "16 مم"],
        }
    )
    result = classify_frame(frame)
    assert result.kind == "unsure"
    assert result.runner_up is not None


def test_a_single_column_is_not_a_table_to_analyse() -> None:
    """عمود واحد مش جدول تحليل، مهما كانت قيمه."""
    frame = pl.DataFrame({"مدين": ["100.00", "200.00", "300.00"]})
    result = classify_frame(frame)
    assert result.kind == "unsure"


def test_an_empty_sheet_says_unsure_not_a_guess() -> None:
    """جدول فاضي: «مش متأكد» وثقة صفر."""
    result = classify_frame(pl.DataFrame())
    assert result.kind == "unsure"
    assert result.confidence == 0.0
