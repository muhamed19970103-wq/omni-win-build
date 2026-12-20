"""الكلمة المختلطة: العربي بيتعكس في مكانه، والأرقام واللاتيني ما بيتلمسوش.

العيب اللي الحارس ده بيقفله: كلمة كاملة كانت بتتعكس، فتاريخ `2024-سبتمبر-30`
طلع `03-سبتمبر-4202`، و`-ACH` طلع `HCA-`، و«تحويل» طلعت «ليوحت». القياس على
كشف حساب بنكي حقيقي (٢٠ ديسمبر ٢٠٢٦): ٢٧٤ خلية تاريخ من ٢٧٤ كانت مقلوبة.
"""

from __future__ import annotations

import pytest

from omni.extract.text_order import word_in_logical_order


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        # تاريخ بمقطع عربي جوه جزيرة لاتينية: الأرقام زي ما هي، والشهر بس بيتظبط.
        ("2024-ﺮﺒﻤﺘﺒﺳ-30", "2024-سبتمبر-30"),
        ("2024-ﺲﻄﺴﻏأ-01", "2024-أغسطس-01"),
        ("2026-01-05", "2026-01-05"),
        # مقطع لاتيني بحت: محتواه وترتيبه ما بيتغيروش.
        ("-ACH", "-ACH"),
        ("12,500.00 EGP", "12,500.00 EGP"),
        # كلمة عربية بحتة: بترجع لترتيبها.
        ("ليوحت", "تحويل"),
        ("ةيدقنلا", "النقدية"),
        # عربي ولاتيني في كلمة واحدة: الترقيم بيمشي مع المقطع اللاتيني.
        ("-ACHتﺎﻛﺮﺷ", "شركات-ACH"),
    ],
)
def test_a_word_is_reordered_by_segment_not_reversed_whole(given: str, expected: str) -> None:
    assert word_in_logical_order(given, right_to_left=True) == expected


def test_a_numeric_word_is_never_reversed() -> None:
    assert word_in_logical_order("125,000.00", right_to_left=True) == "125,000.00"
    assert word_in_logical_order("(1,200.50)", right_to_left=True) == "(1,200.50)"
