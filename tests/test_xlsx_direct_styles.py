"""styles.xml اللي الكاتب المباشر بيكتبه لازم يطابق نفسه: العدّاد والأبناء.

`cellXfs count` كان ١٧ وفيه ١٨ عنصر، وخانة datetime بتشاور على `s="17"` اللي
برّه العدّاد: إكسل بيسامح، والبرامج اللي بتقرا السكيما حرفيًا لأ. الأرقام هنا
بتتحسب من نفس النص اللي بيتكتب في الملف، مش من ثابت في التست.
"""

from __future__ import annotations

import re

from omni.format.numbers import MAX_EXACT_PLACES
from omni.storage import xlsx_direct


def _cell_xfs() -> tuple[int, int]:
    """العدّاد المعلن، وعدد العناصر اللي جوّه فعلًا."""
    block = re.search(r'<cellXfs count="(\d+)">(.*?)</cellXfs>', xlsx_direct._STYLES, re.S)
    assert block is not None, "styles.xml has no cellXfs block"
    return int(block.group(1)), len(re.findall(r"<xf\b", block.group(2)))


def test_the_declared_count_is_the_number_of_children() -> None:
    declared, children = _cell_xfs()
    assert declared == children, f"cellXfs says {declared} and holds {children}"


def test_every_style_index_the_writer_uses_is_inside_the_count() -> None:
    """أي `s=` بيتكتب لازم يكون جوّه العدّاد، وإلا الخانة بتشاور على ستايل مش موجود."""
    declared, _children = _cell_xfs()
    used = {xlsx_direct._STYLE_TEXT, xlsx_direct._STYLE_HEADER, xlsx_direct._STYLE_TITLE}
    used.add(xlsx_direct._STYLE_DATE)
    used.add(xlsx_direct._STYLE_DATETIME)
    used.update(xlsx_direct._style_for(places) for places in range(MAX_EXACT_PLACES + 1))
    assert max(used) < declared, f"style {max(used)} is used but cellXfs declares {declared}"


def test_the_date_style_is_not_the_last_thing_in_the_file_by_accident() -> None:
    """ستايل التاريخ بيجي بعد خانات الأرقام كلها، مش في مكان عشوائي."""
    declared, _children = _cell_xfs()
    assert max(xlsx_direct._STYLE_NUMBERS.values()) + 1 == xlsx_direct._STYLE_DATE
    assert xlsx_direct._STYLE_DATETIME == xlsx_direct._STYLE_DATE + 1
    assert declared > xlsx_direct._STYLE_DATETIME


def test_a_value_that_needs_more_than_four_places_keeps_them() -> None:
    """السقف بقى 12 خانة، والتست كان لسه على 0.0035 (٤ خانات) — DF-222.

    الكاتب كان بيوقف عند أربع خانات، فـ`0.0000123` كان بيتكتب `0.0000`: صفر
    كدّاب على الورق. التست بيطلب التنسيق اللي بيحمل سبع خانات ويتأكد إنه مكتوب
    فعلًا في الملف، وإن الستايل بتاعه جوّه العدّاد.
    """
    needed = 7
    expected = "#,##0." + "0" * needed
    assert f'formatCode="{expected}"' in xlsx_direct._NUM_FMTS, expected
    declared, _children = _cell_xfs()
    assert xlsx_direct._style_for(needed) < declared
    assert needed <= MAX_EXACT_PLACES
