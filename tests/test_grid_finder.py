"""كاشف الجداول الجديد: الشبكة من الخطوط، والخلايا من الكلمات.

الضوابط السالبة هنا هي المهمة: صفحة بلا خطوط مش جدول، وخط واحد مش شبكة،
وكلمة بره الشبكة مش خلية.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from omni.extract.grid_finder import (
    FoundTable,
    _segments,
    find_ruled_tables,
    find_text_tables,
)


@dataclass
class _Drawing:
    """رسم بشكل `get_drawings()`: قاموس فيه `items` بخطوط ('l', نقطة، نقطة)."""

    items: tuple[tuple[object, ...], ...]

    def get(self, name: str, default: object = None) -> object:
        return {"items": self.items, "rect": None}.get(name, default)


def _line(x0: float, y0: float, x1: float, y1: float) -> _Drawing:
    return _Drawing(items=(("l", (x0, y0), (x1, y1)),))


def _grid(xs: list[float], ys: list[float]) -> list[_Drawing]:
    drawings = [_line(xs[0], y, xs[-1], y) for y in ys]
    drawings += [_line(x, ys[0], x, ys[-1]) for x in xs]
    return drawings


def _word(x0: float, y0: float, x1: float, y1: float, text: str) -> tuple[object, ...]:
    return (x0, y0, x1, y1, text, 0, 0, 0)


def test_a_ruled_grid_becomes_a_table_with_its_header() -> None:
    """٣ أعمدة × ٣ صفوف مرسومة بخطوط: الخلايا بتتجمع والعنوان من أول صف.

    الكلمات هنا **بالشكل اللي في الـPDF** (بصري: الحروف معكوسة)، لأن المنتج من
    0.1.19 بيحوّل البصري للمنطقي في `text_order.cell_text` مرة واحدة. الفيكسترا
    قبل كده كانت بتمرّر نص منطقي، فالتحويل بيرجّعه مقلوب — الفيكسترا اتصلحت،
    والمتوقع (نص منطقي) ما اتغيّرش.
    """
    drawings = _grid([40.0, 140.0, 240.0], [100.0, 120.0, 140.0, 160.0])
    words = [
        _word(45, 102, 90, 116, "فنصلا"),
        _word(145, 102, 190, 116, "ةيمكلا"),
        _word(45, 122, 90, 136, "ديدح"),
        _word(145, 122, 190, 136, "12"),
        _word(45, 142, 90, 156, "ساحن"),
        _word(145, 142, 190, 156, "8"),
    ]
    tables = find_ruled_tables(drawings, words)

    assert len(tables) == 1
    table = tables[0]
    assert table.header == ("الصنف", "الكمية")
    assert table.cells[1] == ["حديد", "12"]
    assert table.cells[2] == ["نحاس", "8"]


def test_two_tables_side_by_side_stay_two_tables() -> None:
    """الضابط السالب: خطوط جدولين منفصلين مايتلمّوش في شبكة واحدة."""
    first = _grid([40.0, 140.0, 240.0], [100.0, 120.0, 140.0, 160.0])
    second = _grid([300.0, 400.0, 500.0], [200.0, 220.0, 240.0, 260.0])
    words = [
        _word(45, 102, 90, 116, "أ"),
        _word(145, 102, 190, 116, "ب"),
        _word(45, 122, 90, 136, "ج"),
        _word(145, 122, 190, 136, "د"),
        _word(305, 202, 350, 216, "ه"),
        _word(405, 202, 450, 216, "و"),
        _word(305, 222, 350, 236, "ز"),
        _word(405, 222, 450, 236, "ح"),
    ]
    tables = find_ruled_tables(first + second, words)

    assert len(tables) == 2
    assert tables[0].bbox[1] < tables[1].bbox[1]


def test_a_page_without_lines_has_no_ruled_table() -> None:
    """الضابط السالب: مفيش خطوط، مفيش جدول مرسوم."""
    words = [_word(45, 102, 90, 116, "حديد"), _word(45, 122, 90, 136, "نحاس")]
    assert find_ruled_tables([], words) == []


def test_one_line_is_not_a_grid() -> None:
    """الضابط السالب: خط أفقي واحد مش شبكة."""
    assert find_ruled_tables([_line(40, 100, 240, 100)], []) == []


def test_a_short_rule_is_decoration_not_a_boundary() -> None:
    """خط قصير جوه الجدول مش حدّ: الشبكة بتتبني من الخطوط الطويلة بس."""
    drawings = _grid([40.0, 140.0, 240.0], [100.0, 120.0, 140.0, 160.0])
    drawings.append(_line(45, 110, 60, 110))
    horizontal, _vertical = _segments(drawings)
    assert len(horizontal) == 5
    # القاعدة القصيرة بتتشال، فالشبكة بتتبني من الأربعة الطويلة.
    kept = [s for s in horizontal if (s.end - s.start) >= 0.6 * 200.0]
    assert len(kept) == 4


def test_text_only_table_is_found_by_alignment() -> None:
    """جدول بلا خطوط: أعمدة بفجوة واضحة وصفوف بمراكز السطور."""
    words = [
        _word(50, 90, 90, 100, "Region"),
        _word(200, 90, 240, 100, "Units"),
        _word(50, 110, 90, 120, "Cairo"),
        _word(200, 110, 240, 120, "120"),
        _word(50, 130, 90, 140, "Giza"),
        _word(200, 130, 240, 140, "80"),
    ]
    tables = find_text_tables(words)

    assert len(tables) == 1
    assert tables[0].header == ("Region", "Units")
    assert tables[0].cells[1] == ["Cairo", "120"]


def test_a_single_column_of_text_is_not_a_table() -> None:
    """الضابط السالب: عمود كلام واحد مش جدول."""
    words = [
        _word(50, 90, 120, 100, "كلام"),
        _word(50, 110, 120, 120, "مكتوب"),
        _word(50, 130, 120, 140, "تحت"),
        _word(50, 150, 120, 160, "بعض"),
    ]
    assert find_text_tables(words) == []


def test_a_found_table_says_its_own_box() -> None:
    """الصندوق هو حدود الشبكة نفسها، مش حدود الكلمات."""
    drawings = _grid([40.0, 140.0, 240.0], [100.0, 120.0, 140.0, 160.0])
    words = [
        _word(45, 102, 90, 116, "أ"),
        _word(145, 102, 190, 116, "ب"),
        _word(45, 122, 90, 136, "ج"),
        _word(145, 122, 190, 136, "د"),
        _word(45, 142, 90, 156, "ه"),
        _word(145, 142, 190, 156, "و"),
    ]
    table = find_ruled_tables(drawings, words)[0]
    assert isinstance(table, FoundTable)
    assert table.bbox == pytest.approx((40.0, 100.0, 240.0, 160.0))
