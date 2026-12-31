"""كل عيب في `OPEN-DEFECTS.md` ليه **سطر `- الحالة:` واحد** مش اتنين.

كان فيه ١٠ إدخالات بسطرين: واحد بيقول «مفتوح» والتاني «مقفول/اتصلح». العدّاد
اللي بيسأل «كام عيب مفتوح» كان بيعدّهم مفتوحين — فالطابور كان أطول من الحقيقة،
واللي بيقرا البند بيلاقي جملتين متضادتين (٢٩ ديسمبر ٢٠٢٦).

الحارس ده مابيفرضش صيغة واحدة على الملف: بنود كتير بتكتب حالتها بصيغة تانية
(`**الحالة:**` أو سطر عادي)، وتوحيدهم إعادة كتابة ٢٨٩ إدخال مش شغل عيب. اللي
بيتحرس عليه هو التكرار: بند واحد مايبقاش فيه سطرين `- الحالة:`.
"""

from __future__ import annotations

import re
from pathlib import Path

DEFECTS = Path(__file__).resolve().parents[1] / "docs" / "OPEN-DEFECTS.md"
#: A status line, with or without the bold markers a few entries write around the
#: word: `- **الحالة: اتصلح**` is the same line as `- الحالة: اتصلح`, and it used to be
#: invisible to this guard, which is how DF-122 carried two (31 December 2026).
STATUS = re.compile(r"(?m)^-\s+\*{0,2}الحالة: (.+)$")


def _entries() -> list[tuple[str, list[str]]]:
    text = DEFECTS.read_text(encoding="utf-8")
    return [(block.splitlines()[0], STATUS.findall(block)) for block in re.split(r"(?m)^## ", text)[1:]]


def test_no_entry_carries_two_status_lines() -> None:
    """سطرين حالة في بند واحد = عدّاد غلط وقراءة متناقضة."""
    doubled = [(head, statuses) for head, statuses in _entries() if len(statuses) > 1]
    assert doubled == [], f"إدخالات بسطرين حالة: {[head[:40] for head, _ in doubled]}"


def test_the_file_still_has_entries_to_check() -> None:
    """حارس على الحارس: لو الملف اتقرا فاضي، التست فوق بيعدّي وهو مش بيقيس."""
    assert len(_entries()) > 200
