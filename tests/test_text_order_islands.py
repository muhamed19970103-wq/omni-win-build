"""الكلمة المختلطة: العربي بيتعكس في مكانه، والأرقام واللاتيني ما بيتلمسوش.

العيب اللي الحارس ده بيقفله: كلمة كاملة كانت بتتعكس، فتاريخ `2024-سبتمبر-30`
طلع `03-سبتمبر-4202`، و`-ACH` طلع `HCA-`، و«تحويل» طلعت «ليوحت». القياس على
كشف حساب بنكي حقيقي (٢٠ ديسمبر ٢٠٢٦): ٢٧٤ خلية تاريخ من ٢٧٤ كانت مقلوبة.
"""

from __future__ import annotations

import pytest

from omni.extract.text_order import cell_text, word_in_logical_order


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


def test_two_latin_words_take_their_place_in_the_cell_direction() -> None:
    """كلمتين لاتينيتين بينهم مسافة = جزيرتين، ومكانهم باتجاه الخلية.

    الإحداثيات من كشف البنك الحقيقي (`-Off` عند ٢٣١ و`us` عند ٢٤٥): الخلية
    عربية، فاللي على اليمين (`us`) بيجي الأول — `us -Off` مش `-Off us`.
    """
    arabic_cell = [
        (231.0, 243.0, 335.0, "-Off"),
        (245.0, 252.0, 335.0, "us"),
        (255.0, 270.0, 335.0, "تابترم"),
        (278.0, 280.0, 335.0, "-"),
        (282.0, 300.0, 335.0, "يلهالا"),
        (304.0, 320.0, 335.0, "كنبلا"),
        (323.0, 345.0, 335.0, "ةلومع"),
    ]
    assert cell_text(arabic_cell) == "عمولة البنك الاهلي - مرتبات us -Off"


def test_a_latin_only_cell_still_reads_left_to_right() -> None:
    latin_cell = [(200.0, 240.0, 50.0, "ACH"), (245.0, 300.0, 50.0, "Transfer")]
    assert cell_text(latin_cell) == "ACH Transfer"
