"""نوع المستند المحاسبي: سبعة أنواع، كل واحد بيتعرّف من محتواه.

الضوابط السالبة هي المهمة: ملف بلا إشارة = «مش معروف»، وملف نصي بأعمدة
محاسبية بس من غير أرقام = «مش معروف» كمان.
"""

from __future__ import annotations

import polars as pl
import pytest

from omni.analysis.document_kind import (
    DOCUMENT_LABELS,
    classify_document,
    label_for,
)


def _trial_balance() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "كود الحساب": ["101", "102"],
            "اسم الحساب": ["صندوق", "بنك"],
            "مدين": [100.0, 200.0],
            "دائن": [0.0, 50.0],
            "الرصيد": [100.0, 150.0],
        }
    )


def _expenses() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "التاريخ": ["2026-01-01", "2026-01-02"],
            "بند المصروف": ["إيجار", "كهرباء"],
            "المبلغ": [5000.0, 700.0],
        }
    )


def _revenues() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "التاريخ": ["2026-01-01"],
            "بند الإيراد": ["مبيعات"],
            "المبلغ": [9000.0],
        }
    )


def _line_items() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "البيان": ["حديد", "نحاس"],
            "الكمية": [10, 5],
            "سعر الوحدة": [100.0, 200.0],
            "إجمالي": [1000.0, 1000.0],
        }
    )


def _invoice() -> pl.DataFrame:
    return pl.DataFrame(
        {"رقم الفاتورة": ["INV-1"], "العميل": ["أ"], "الإجمالي": [500.0], "ضريبة": [70.0]}
    )


def _contract() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "الطرف الأول": ["شركة أ"],
            "الطرف الثاني": ["شركة ب"],
            "تاريخ البداية": ["2026-01-01"],
            "تاريخ النهاية": ["2027-01-01"],
            "القيمة": [12000.0],
        }
    )


def _bank_statement() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "التاريخ": ["2026-01-01", "2026-01-02"],
            "البيان": ["إيداع", "سحب"],
            "مدين": [0.0, 500.0],
            "دائن": [1000.0, 0.0],
            "الرصيد الجاري": [1000.0, 500.0],
        }
    )


@pytest.mark.parametrize(
    ("builder", "expected"),
    [
        (_trial_balance, "trial_balance"),
        (_expenses, "expenses"),
        (_revenues, "revenues"),
        (_line_items, "line_items"),
        (_invoice, "invoice"),
        (_contract, "contract"),
        (_bank_statement, "bank_statement"),
    ],
)
def test_each_accounting_type_is_named_from_its_columns(builder, expected: str) -> None:
    """كل نوع من السبعة بيطلع باسمه، وبثقة كافية عشان الشيب يقوله."""
    classification = classify_document(builder())
    assert classification.kind == expected
    assert classification.sure is True
    assert classification.label == DOCUMENT_LABELS[expected]


def test_a_statement_is_not_a_trial_balance() -> None:
    """الضابط السالب: كشف البنك وميزان المراجعة فيهم مدين/دائن — والفرق بالكلمة المميزة."""
    assert classify_document(_bank_statement()).kind == "bank_statement"
    assert classify_document(_trial_balance()).kind == "trial_balance"


def test_text_with_no_numbers_is_not_a_document_type() -> None:
    """أعمدة محاسبية بلا رقم واحد مش مستند محاسبي: النوع مايتقالش."""
    frame = pl.DataFrame({"الحساب": ["صندوق", "بنك"], "مدين": ["لا", "لا"], "دائن": ["لا", "لا"]})
    classification = classify_document(frame)
    assert classification.sure is False
    assert label_for(classification) == DOCUMENT_LABELS["unknown"]


def test_a_table_with_no_accounting_words_stays_unknown() -> None:
    """الضابط السالب: أعمدة عادية (اسم/ملاحظات) مش نوع محاسبي."""
    frame = pl.DataFrame({"الاسم": ["أ", "ب"], "ملاحظات": ["س", "ص"], "رقم": [1, 2]})
    assert classify_document(frame).kind == "unknown"


def test_an_empty_frame_is_unknown_not_a_crash() -> None:
    """ملف فاضي أو None: «مش معروف»، مش استثناء."""
    assert classify_document(None).kind == "unknown"
    assert classify_document(pl.DataFrame()).kind == "unknown"


def test_the_label_is_what_the_chip_shows() -> None:
    """الشيب بيقرا الاسم من نفس الخريطة، فالاسم واحد في مكان واحد."""
    classification = classify_document(_trial_balance())
    assert label_for(classification) == "ميزان مراجعة"
    assert classification.to_dict()["sure"] is True


# ------------------------------------------- النوع من محتوى البنود (شكل Odoo)


def test_a_plain_expense_file_is_named_from_its_line_items() -> None:
    """«التاريخ · البند · المبلغ» وبنوده إيجار ورواتب: تحليل مصاريف.

    ده أبسط شكل مصاريف ممكن، وكان بيطلع «ملف محاسبي» لأن عناوينه ما فيهاش
    كلمة «مصروف».
    """
    frame = pl.DataFrame(
        {
            "التاريخ": ["2026-01-05", "2026-01-12", "2026-02-05"],
            "البند": ["إيجار المكتب", "رواتب", "كهرباء"],
            "المبلغ": ["18,000.00", "96,000.00", "2,400.00"],
            "ملاحظات": ["", "", ""],
        }
    )
    classification = classify_document(frame)
    assert classification.kind == "expenses"
    assert classification.sure is True
    assert classification.label == "تحليل مصاريف"


def test_a_plain_revenue_file_is_named_from_its_line_items() -> None:
    """نفس الشكل وبنوده مبيعات وخدمات: تحليل إيرادات."""
    frame = pl.DataFrame(
        {
            "التاريخ": ["2026-01-05", "2026-02-05"],
            "البند": ["مبيعات جملة", "خدمات صيانة"],
            "المبلغ": ["10,000.00", "4,000.00"],
        }
    )
    classification = classify_document(frame)
    assert classification.kind == "revenues"
    assert classification.label == "تحليل إيرادات"


def test_line_items_with_no_expense_or_revenue_words_stay_unknown() -> None:
    """الضابط السلبي: بند محايد («بند أ») مايتقالش عليه مصاريف."""
    frame = pl.DataFrame(
        {
            "التاريخ": ["2026-01-05", "2026-02-05"],
            "البند": ["بند أ", "بند ب"],
            "المبلغ": ["1,000.00", "2,000.00"],
        }
    )
    assert classify_document(frame).kind == "unknown"


def test_a_label_column_without_an_amount_column_is_not_money() -> None:
    """بنود بلا مبلغ: مفيش تحليل فلوس يتقال عليه."""
    frame = pl.DataFrame(
        {
            "البند": ["إيجار", "رواتب"],
            "ملاحظات": ["شهري", "شهري"],
        }
    )
    assert classify_document(frame).kind == "unknown"
