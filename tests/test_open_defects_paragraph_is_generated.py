"""فقرة العدّ في `docs/OPEN-DEFECTS.md` مولّدة، مش مكتوبة بإيد.

الفقرة كانت بتدّعي إنها محسوبة بـ`scripts/count_open_defects.py` وهي مكتوبة بإيد:
عدّت 139 مقفول والملف فيه 140 بعد ما DF-104 اتقفل. الاختبار ده بيقارن **السطر
كله** بالناتج المولّد، فأي تعديل بإيد بيتكشف — والأرقام والتواريخ وأسماء البنود
الجزئية كلها بتيجي من الملف نفسه.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import count_open_defects as counter  # noqa: E402


def test_the_paragraph_is_exactly_what_the_script_generates() -> None:
    text = counter.DOC.read_text(encoding="utf-8")
    match = counter._PARAGRAPH.search(text)
    assert match is not None, "فقرة العدّ اختفت من الملف"
    assert match.group(0) == counter.paragraph(text), (
        "الفقرة مش مطابقة للمولّد — شغّل scripts/count_open_defects.py --write"
    )


def test_the_script_reproduces_the_partial_list() -> None:
    """البنود الجزئية اللي في الفقرة هي اللي في الملف، مش قائمة مكتوبة بإيد."""
    text = counter.DOC.read_text(encoding="utf-8")
    line = counter.paragraph(text)
    for code, status in counter.entries(text):
        if (
            status
            and counter.classify(status) == "open"
            and any(word in status or word in status.lower() for word in counter._PARTIAL)
        ):
            assert code in line, f"{code} جزئي ومش مذكور في فقرة العدّ"
