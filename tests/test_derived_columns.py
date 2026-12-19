"""العمود الرقمي المشتق: الأصل مايتغيّرش، والقيمة اللي مش رقم بتفضل فاضية."""

from __future__ import annotations

import polars as pl
import pytest

from omni.analysis.derived import (
    DERIVED_SUFFIX,
    MAX_ROWS,
    note,
    parse_number,
    with_derived,
)


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("١٢ مم", (12.0, "مم")),
        ("12 mm", (12.0, "mm")),
        ("1,200.50 ج.م", (1200.5, "ج.م")),
        ("١٬٢٠٠٫٥ ج.م", (1200.5, "ج.م")),
        ("1.200,50", (1200.5, None)),
        ("±0.5", (0.5, None)),
        ("١٢ ± ٠٫٥", (12.0, None)),
        ("م² 25", (25.0, "م²")),
        ("5 كجم", (5.0, "كجم")),
        ("12", (12.0, None)),
    ],
)
def test_a_number_with_a_unit_becomes_a_number(
    cell: str, expected: tuple[float, str | None]
) -> None:
    """«١٢ مم» و«1,200.50 ج.م» أرقام؛ الوحدة بتتشال والرقم بيفضل."""
    assert parse_number(cell) == expected


@pytest.mark.parametrize("cell", ["غير متاح", "abc12", "", "١٢ و ١٥", None])
def test_what_cannot_be_read_stays_empty(cell: str | None) -> None:
    """مفيش تخمين: خلية فيها كلام أو أكتر من رقم بترجع فاضية."""
    assert parse_number(cell)[0] is None


def test_the_original_column_is_not_touched() -> None:
    """الضابط السالب: قيم الأصل زي ما هي بايت بايت، والمشتق عمود جديد جانبه."""
    frame = pl.DataFrame({"القطر": ["12 مم", "14 مم", None], "المادة": ["حديد", "نحاس", "حديد"]})
    enriched, added = with_derived(frame)

    assert frame.columns == ["القطر", "المادة"]
    assert enriched.columns == ["القطر", "المادة", f"القطر{DERIVED_SUFFIX}"]
    assert enriched.get_column("القطر").to_list() == frame.get_column("القطر").to_list()
    assert enriched.get_column(f"القطر{DERIVED_SUFFIX}").to_list() == [12.0, 14.0, None]
    assert [item.name for item in added] == [f"القطر{DERIVED_SUFFIX}"]
    assert added[0].source == "القطر"
    assert added[0].unit == "مم"
    assert added[0].parsed == 2


def test_a_numeric_column_gets_no_twin() -> None:
    """عمود رقمي أصلًا مبياخدش عمود مشتق: مفيش عمود زيادة بلا سبب."""
    frame = pl.DataFrame({"المبلغ": [1200.5, 900.0], "الاسم": ["أ", "ب"]})
    enriched, added = with_derived(frame)
    assert added == []
    assert enriched is frame


def test_a_text_column_that_is_not_numbers_gets_no_twin() -> None:
    """الضابط السالب: عمود كلام مبيتحوّلش لعمود رقمي كله فاضي."""
    frame = pl.DataFrame({"البيان": ["فاتورة أول الشهر", "سداد", "مرتجع"]})
    enriched, added = with_derived(frame)
    assert added == []
    assert enriched is frame


def test_a_huge_table_is_left_alone() -> None:
    """فوق حد الصفوف بنسيب الجدول زي ما هو بدل ما نقراه كله في الذاكرة."""
    frame = pl.DataFrame({"القطر": ["12 مم"] * (MAX_ROWS + 1)})
    enriched, added = with_derived(frame)
    assert added == []
    assert enriched is frame


def test_the_note_names_the_derived_column_and_its_source() -> None:
    """جملة التصدير بتقول اسم العمود المشتق وأصله، عشان محدش يفتكره أصلي."""
    frame = pl.DataFrame({"القطر": ["12 مم", "14 مم"]})
    _enriched, added = with_derived(frame)
    assert note(added) == f"القطر{DERIVED_SUFFIX} من القطر"
    assert note([]) == ""
