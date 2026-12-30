"""كاشف جداول الصفحة من خطوطها وكلماتها — بديل كاشف PyMuPDF (DF-100).

الكاشف القديم كان `page.find_tables()` من PyMuPDF، وده كان آخر مكان في المسار
بيمسك مكتبة مش حرة. البديل هنا بيشتغل على حاجتين موجودين أصلًا في `omni.pdf`:

1. **الخطوط المتجهة** (`get_drawings`): كل خط أفقي أو رأسي بيتحوّل لحدّ في
   الشبكة. تقاطع الخطوط بيحدّد الخلايا.
2. **الكلمات** (`get_text("words")`): كل كلمة بتتسند للخلية اللي مركزها جواها.

ومسار تاني للجداول اللي بلا خطوط: الكلمات بتتقسم لأعمدة بفجوات المحاذاة،
وبتتجمع في صفوف بمراكز السطور. ده بيغطي الجداول المرسومة بالمسافات بس.

القواعد اللي بيمشي عليها:
- الحدّ اللي بيعدّي لازم يكون طويل (RULE_SPAN_SHARE من عرض/ارتفاع الشبكة)؛
  خط صغير تحت خلية زينة مش حدّ.
- الخطوط اللي أقل من ٢ أفقية + ٢ رأسية مش شبكة.
- خلية فاضية بتفضل فاضية: مفيش تخمين ومفيش دمج من غير دليل.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass
from typing import Any, Final

from omni.extract.text_order import cell_text

#: مسافة التسامح بين إحداثيين يعتبروا نفس الحدّ.
RULE_TOLERANCE: Final = 1.5

#: الحدّ لازم يغطي النسبة دي من الشبكة عشان يعدّ.
RULE_SPAN_SHARE: Final = 0.6

#: أقل عدد خطوط أفقية ورأسية عشان نعتبر الرسم شبكة.
MIN_HORIZONTAL: Final = 2
MIN_VERTICAL: Final = 2

#: أقل عدد مقاطع في رسمة عشان نعتبرها مسار مرسوم (خطوط خلية) مش نص.
MIN_PATH_ITEMS: Final = 2

#: تسامح «نفس الخط» عند لم المقاطع المتصلة (مش تسامح تجميع الحدود).
SAME_LINE_TOLERANCE: Final = 0.2

SEGMENT_GAP: Final = 1.0

#: الفاصل المرسوم خانة خانة بيقف عند الحد الرأسي ويسيب شعرة (نصف نقطة) بين
#: القطعتين. من غير الفجوة دي القطعتين مش «ملامسة»، وكل واحدة أقصر من شرط
#: الطول فبتتشال — فتقرير البرنامج نفسه طلع ١×٢ بدل ٤×٢. نقطة واحدة فجوة
#: مسموحة، وسطرين على ١٤٣٫٨ و١٤٤٫٢ لسه سطرين (التسامح على الإحداثي ٠٫٢).

#: أقل عدد خلايا فيها نص عشان نرجّع جدول.
MIN_FILLED_CELLS: Final = 4

#: أقصى مسافة بين كلمتين في نفس الخلية عشان يتلمّوا في سطر واحد.
WORD_GAP: Final = 12.0


@dataclass(frozen=True)
class FoundTable:
    """جدول كما لقاه الكاشف: صندوقه، خلاياه، وعناوين أول صف."""

    bbox: tuple[float, float, float, float]
    cells: list[list[str]]
    header: tuple[str, ...]


@dataclass(frozen=True)
class _Segment:
    """خط: أفقي (y ثابت) أو رأسي (x ثابت)، بمداه على المحور التاني."""

    fixed: float
    start: float
    end: float


def _clusters(values: list[float], tolerance: float = RULE_TOLERANCE) -> list[float]:
    """إحداثيات متقاربة بتتلم في حدّ واحد، بترتيب تصاعدي."""
    ordered = sorted(values)
    groups: list[list[float]] = []
    for value in ordered:
        if groups and abs(value - groups[-1][-1]) <= tolerance:
            groups[-1].append(value)
        else:
            groups.append([value])
    return [sum(group) / len(group) for group in groups]


def _cluster_with(starts: list[float], *, tolerance: float) -> list[float]:
    """تجميع مواضع الأعمدة بتسامح مخصّص."""
    return _clusters(starts, tolerance)


def _rect_coords(rect: Any) -> tuple[float, float, float, float]:
    """حدود مستطيل، سواء جا `Rect` أو tuple."""
    if hasattr(rect, "x0"):
        return float(rect.x0), float(rect.y0), float(rect.x1), float(rect.y1)
    return float(rect[0]), float(rect[1]), float(rect[2]), float(rect[3])


def _coords(point: Any) -> tuple[float, float]:
    """إحداثيا نقطة، سواء جت `Point` أو tuple."""
    if hasattr(point, "x") and hasattr(point, "y"):
        return float(point.x), float(point.y)
    return float(point[0]), float(point[1])


def _segments(drawings: list[Any]) -> tuple[list[_Segment], list[_Segment]]:
    """الخطوط الأفقية والرأسية من رسومات الصفحة."""
    horizontal: list[_Segment] = []
    vertical: list[_Segment] = []
    for drawing in drawings:
        for item in drawing.get("items") or ():
            if not item:
                continue
            if item[0] == "re":
                # المستطيل بيتفكّ لأربع خطوط: نماذج كتير بترسم خلاياها مستطيلات
                # مش خطوط، ومن غير التفكيك ده الجدول بيضيع كله (form_en).
                rect = item[1]
                x0, y0, x1, y1 = _rect_coords(rect)
                horizontal.append(_Segment(y0, x0, x1))
                horizontal.append(_Segment(y1, x0, x1))
                vertical.append(_Segment(x0, y0, y1))
                vertical.append(_Segment(x1, y0, y1))
                continue
            if item[0] != "l":
                continue
            start, end = item[1], item[2]
            # النقاط بتيجي كـ`Point` (له `.x`/`.y`) أو كـtuple، حسب المصدر.
            x0, y0 = _coords(start)
            x1, y1 = _coords(end)
            if abs(y1 - y0) <= RULE_TOLERANCE and abs(x1 - x0) > RULE_TOLERANCE:
                horizontal.append(_Segment((y0 + y1) / 2, min(x0, x1), max(x0, x1)))
            elif abs(x1 - x0) <= RULE_TOLERANCE and abs(y1 - y0) > RULE_TOLERANCE:
                vertical.append(_Segment((x0 + x1) / 2, min(y0, y1), max(y0, y1)))
    return _merge_collinear(horizontal), _merge_collinear(vertical)


def _merge_collinear(segments: list[_Segment]) -> list[_Segment]:
    """خطوط على نفس الإحداثي وملامسة لبعضها بتتلم في خط واحد طويل.

    نماذج كتير بترسم **كل خلية مستطيل لوحده** (spaces.pdf: ١٢ مستطيل للجدول).
    ساعتها كل خط رأسي طوله ١٨ نقطة والجدول طوله ٧٢ — فاختبار «الخط لازم يغطي
    ٦٠٪ من الشبكة» بيرمي كل الحدود، والجدول بيتقرا بالتخمين على المسافات ويطلع
    عمودين. اللم الأول، وبعد كده الاختبار بيقيس الحد الحقيقي.
    """
    merged: list[_Segment] = []
    for segment in sorted(segments, key=lambda item: (round(item.fixed, 1), item.start)):
        if merged:
            last = merged[-1]
            # نفس الخط بالظبط (مش «قريب»): عمودين بينهم نقطة واحدة هما عمودين،
            # وضمّهم كان بيقلّل الأعمدة (صفحة MIT: ٦ أعمدة بقت ٥).
            same_line = abs(last.fixed - segment.fixed) <= SAME_LINE_TOLERANCE
            if same_line and segment.start <= last.end + SEGMENT_GAP:
                merged[-1] = _Segment(last.fixed, last.start, max(last.end, segment.end))
                continue
        merged.append(segment)
    return merged


def _long_enough(segments: list[_Segment], span: float) -> list[_Segment]:
    """الخطوط اللي بتغطي نسبة معقولة من الشبكة — الباقي زينة."""
    if span <= 0:
        return []
    return [
        segment for segment in segments if (segment.end - segment.start) >= span * RULE_SPAN_SHARE
    ]


def _grid_lines(
    horizontal: list[_Segment], vertical: list[_Segment]
) -> tuple[list[float], list[float]] | None:
    """إحداثيات حدود الشبكة: (xs, ys) أو None لو مش شبكة."""
    if len(horizontal) < MIN_HORIZONTAL or len(vertical) < MIN_VERTICAL:
        return None
    # الخط الأفقي بيمتد على محور x، فطوله بيتقاس مقابل عرض الجدول؛ والرأسي
    # بيمتد على y، فطوله بيتقاس مقابل ارتفاعه.
    table_width = max(s.end for s in horizontal) - min(s.start for s in horizontal)
    table_height = max(s.end for s in vertical) - min(s.start for s in vertical)
    kept_h = _long_enough(horizontal, table_width)
    kept_v = _long_enough(vertical, table_height)
    if len(kept_h) < MIN_HORIZONTAL or len(kept_v) < MIN_VERTICAL:
        return None
    # حواف الجدول من الخطوط الأفقية كمان: في ملفات بترسم كل خلية مستطيل، حافة
    # العمود الأول مش بتيجي كخط رأسي (spaces.pdf: x=60 مش في الخطوط)، فالجدول
    # كان بيتقري بعمود ناقص. مدى الخطوط الأفقية بيقول الحافتين.
    edges = [min(segment.start for segment in kept_h), max(segment.end for segment in kept_h)]
    xs = _clusters([segment.fixed for segment in kept_v] + edges)
    ys = _clusters([segment.fixed for segment in kept_h])
    if len(xs) < 2 or len(ys) < 2:
        return None
    return xs, ys


def _word_rows(words: list[Any]) -> list[tuple[float, float, float, str]]:
    """الكلمات كـ(س البداية، س النهاية، مركز الصف، النص)."""
    rows: list[tuple[float, float, float, str]] = []
    for word in words:
        if len(word) < 5:
            continue
        x0, y0, x1, y1 = (float(value) for value in word[:4])
        text = str(word[4])
        rows.append((x0, x1, (y0 + y1) / 2, text))
    return rows


#: حروف عربية: وجود أي واحد منهم بيقول إن الخلية عربية.
_ARABIC_LETTER = re.compile(r"[\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]")
#: حروف لاتينية: بتقيس إذا كانت الخلية إنجليزية أكتر من عربية.
_LATIN_LETTER = re.compile(r"[A-Za-z]")
#: أشكال الحروف التقديمية (ﺍﻟﺒﻴﺎﻥ): النص بيها جاي بترتيب بصري.
_PRESENTATION_LETTER = re.compile(r"[\ufb50-\ufdff\ufe70-\ufeff]")


def _cell_text(words: list[tuple[float, float, float, str]]) -> str:
    """نص خلية واحدة بالترتيب المنطقي — القاعدة في `text_order.cell_text`."""
    return cell_text(words)


def _table_from_grid(
    xs: list[float], ys: list[float], words: list[tuple[float, float, float, str]]
) -> FoundTable | None:
    """شبكة حدود + كلمات → جدول، أو None لو الخلايا المليانة أقل من الحد."""
    cells: list[list[list[tuple[float, float, float, str]]]] = [
        [[] for _ in range(len(xs) - 1)] for _ in range(len(ys) - 1)
    ]
    for word in words:
        centre_x = (word[0] + word[1]) / 2
        centre_y = word[2]
        column = _index_of(xs, centre_x)
        row = _index_of(ys, centre_y)
        if column is None or row is None:
            continue
        cells[row][column].append(word)
    rows = [[_cell_text(cell) for cell in row] for row in cells]
    filled = sum(1 for row in rows for cell in row if cell)
    if filled < MIN_FILLED_CELLS:
        return None
    header = tuple(rows[0]) if rows else ()
    bbox = (xs[0], ys[0], xs[-1], ys[-1])
    return FoundTable(bbox=bbox, cells=rows, header=header)


def _index_of(edges: list[float], value: float) -> int | None:
    """رقم الخانة اللي القيمة جواها، أو None لو بره الشبكة."""
    for index in range(len(edges) - 1):
        if edges[index] <= value < edges[index + 1]:
            return index
    return None


def _boxes(
    horizontal: list[_Segment], vertical: list[_Segment]
) -> list[tuple[float, float, float, float]]:
    """صندوق كل خط: الأفقي بيمتد على x، والرأسي على y."""
    boxes = [(s.start, s.fixed, s.end, s.fixed) for s in horizontal]
    boxes += [(s.fixed, s.start, s.fixed, s.end) for s in vertical]
    return boxes


def _touching(
    one: tuple[float, float, float, float], other: tuple[float, float, float, float]
) -> bool:
    """الخطين بيتقاطعوا أو بيتلامسوا (بتسامح)."""
    return (
        one[0] <= other[2] + RULE_TOLERANCE
        and one[2] >= other[0] - RULE_TOLERANCE
        and one[1] <= other[3] + RULE_TOLERANCE
        and one[3] >= other[1] - RULE_TOLERANCE
    )


def _groups(
    horizontal: list[_Segment], vertical: list[_Segment]
) -> list[tuple[list[_Segment], list[_Segment]]]:
    """الخطوط مقسومة لمجموعات متصلة: جدولين على صفحة واحدة = مجموعتين.

    من غير التقسيم ده خطوط جدولين جنب بعض بتتلم في شبكة واحدة واسعة، وكل
    خلاياها الفاضية بتضيّع الجدولين (شوف `table_nested`: اتنين بقوا صفر).
    """
    boxes = _boxes(horizontal, vertical)
    parent = list(range(len(boxes)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for first in range(len(boxes)):
        for second in range(first + 1, len(boxes)):
            if _touching(boxes[first], boxes[second]):
                parent[find(second)] = find(first)
    buckets: dict[int, tuple[list[_Segment], list[_Segment]]] = {}
    for index in range(len(boxes)):
        root = find(index)
        bucket = buckets.setdefault(root, ([], []))
        # النص فوق بيبني الصناديق: الأفقي الأول وبعده الرأسي، فالترتيب هو نفس
        # ترتيب القائمتين.
        if index < len(horizontal):
            bucket[0].append(horizontal[index])
        else:
            bucket[1].append(vertical[index - len(horizontal)])
    return [group for group in buckets.values() if group[0] and group[1]]


def find_ruled_tables(drawings: list[Any], words: list[Any]) -> list[FoundTable]:
    """الجداول المرسومة بخطوط: شبكة لكل مجموعة خطوط متصلة، والنص من الكلمات."""
    horizontal, vertical = _segments(drawings)
    found: list[FoundTable] = []
    rows = _word_rows(words)
    for group_h, group_v in _groups(horizontal, vertical):
        grid = _grid_lines(group_h, group_v)
        if grid is None:
            continue
        xs, ys = grid
        table = _table_from_grid(xs, ys, rows)
        if table is not None:
            found.append(table)
    found.sort(key=lambda table: (table.bbox[1], table.bbox[0]))
    return found


#: تسامح تجميع السطور والكلمات في عمود واحد.
ROW_TOLERANCE: Final = 3.0

#: أقل عدد صفوف في جدول بمحاذاة النص.
MIN_TEXT_ROWS: Final = 3

#: نسبة الأعمدة المشتركة بين صفين عشان يبقوا في نفس الجدول.
SHARED_COLUMN_SHARE: Final = 0.5

#: تسامح تجميع مواضع الأعمدة: أعمدة الجدول بتفصلها مسافات أكبر من كده بكتير،
#: والتسامح الضيّق كان بيقسّم عمود واحد لاتنين (١٢ عمود بدل ٩ في جدول Shewhart).
COLUMN_TOLERANCE: Final = 12.0

#: أقل مسافة بين عمودين عشان يبقوا عمودين مش كلمة مقطوعة.
MIN_COLUMN_GAP: Final = 6.0

#: أقل نسبة صفوف فيها أكتر من كلمة عشان البلوك يبقى جدول.
MIN_MULTI_WORD_SHARE: Final = 0.6

#: نسبة الصفوف اللي لازم العمود يظهر فيها عشان يبقى عمود جدول.
COLUMN_SHARE: Final = 0.3

#: نقاط القيادة (dotted leaders) بتوصل عنوان برقم صفحة: دي قائمة أو فهرس مش
#: جدول. نفس الحد اللي في `tables.py`، وأي بلوك بيعدّيه بيترفض.
LEADER_DOTS_MIN: Final = 4
LEADER_CELL_SHARE_MAX: Final = 0.05
_LEADER: Final = re.compile(r"\.{%d,}" % LEADER_DOTS_MIN)  # noqa: UP031 - f-string would double the braces


def _looks_like_leaders(table: FoundTable) -> bool:
    """الجدول خلاياه نقاط قيادة؟ يبقى فهرس/قائمة، مش جدول."""
    cells = [cell for row in table.cells for cell in row if cell]
    if not cells:
        return False
    leaders = sum(1 for cell in cells if _LEADER.search(cell))
    return leaders / len(cells) > LEADER_CELL_SHARE_MAX


def _row_bands(
    words: list[tuple[float, float, float, str]],
) -> list[list[tuple[float, float, float, str]]]:
    """الكلمات مقسومة سطور: كل سطر كلماته مرتّبة من الشمال لليمين."""
    ordered = sorted(words, key=lambda word: (word[2], word[0]))
    bands: list[list[tuple[float, float, float, str]]] = []
    for word in ordered:
        if bands and abs(word[2] - bands[-1][0][2]) <= ROW_TOLERANCE:
            bands[-1].append(word)
        else:
            bands.append([word])
    return [sorted(band, key=lambda word: word[0]) for band in bands]


def _anchors(band: list[tuple[float, float, float, str]]) -> list[float]:
    """مواضع بداية الكلمات في سطر، بعد لمّ المتقارب."""
    return _clusters([word[0] for word in band])


#: المسافة اللي بتفرّق عمودين = أكبر من كذا ضعف المسافة العادية بين كلمتين.
COLUMN_GAP_FACTOR: Final = 2.5


def _column_boundaries(block: list[list[tuple[float, float, float, str]]]) -> list[float]:
    """حدود الأعمدة من **مواضع** الكلمات: تداخل في x = عمود واحد.

    كلمات العمود الواحد إحداثياتها متداخلة أفقيًا، والعمود اللي بعده بيفصله فراغ
    كبير. الفراغ «الكبير» بيتقاس على **الربع الأول** من المسافات اللي في نفس
    السطر: الوسيط بيقع على فراغات الأعمدة نفسها فيبقى الحد كبير ويبلع الحد
    الحقيقي. الملفات المرسومة برمجيًا (كشوف بوابات البنوك) هي اللي بتتأثر:
    كل كلمة موضعها لوحدها، وخلية «Rent Expense» كانت بتطلع عمودين.
    """
    spans = sorted((word[0], word[1]) for band in block for word in band)
    if not spans:
        return []
    inside: list[float] = []
    for band in block:
        ordered = sorted(band, key=lambda word: word[0])
        inside.extend(
            gap
            for previous, word in itertools.pairwise(ordered)
            if (gap := word[0] - previous[1]) > 0
        )
    inside.sort()
    typical = inside[len(inside) // 4] if inside else 0.0
    threshold = max(MIN_COLUMN_GAP, COLUMN_GAP_FACTOR * typical)
    boundaries: list[float] = []
    reach = spans[0][1]
    for start, end in spans[1:]:
        if start - reach >= threshold:
            boundaries.append((reach + start) / 2)
        reach = max(reach, end)
    return boundaries


def _shares(one: list[float], other: list[float]) -> bool:
    """الصفين ليهم نفس الأعمدة بنسبة مشتركة كافية."""
    if not one or not other:
        return False
    shared = sum(1 for value in one if any(abs(value - peer) <= ROW_TOLERANCE for peer in other))
    return shared >= SHARED_COLUMN_SHARE * min(len(one), len(other))


def _blocks_by_position(
    bands: list[list[tuple[float, float, float, str]]],
) -> list[list[list[tuple[float, float, float, str]]]]:
    """تجميع السطور اللي بتشترك في نفس مواضع الأعمدة (الطريقة الأصلية)."""
    blocks: list[list[list[tuple[float, float, float, str]]]] = []
    for band in bands:
        anchors = _anchors(band)
        if blocks and _shares(anchors, _anchors(blocks[-1][-1])):
            blocks[-1].append(band)
        else:
            blocks.append([band])
    return blocks


def _blocks_by_first_column(
    bands: list[list[tuple[float, float, float, str]]],
) -> list[list[list[tuple[float, float, float, str]]]]:
    """تجميع بأول خانة: الأرقام بتتحاذى يمين فبداياتها مختلفة عن بعضها."""
    blocks: list[list[list[tuple[float, float, float, str]]]] = []
    for band in bands:
        anchors = _anchors(band)
        previous = _anchors(blocks[-1][-1]) if blocks else []
        if (
            blocks
            and len(anchors) >= 2
            and len(previous) >= 2
            and abs(anchors[0] - previous[0]) <= ROW_TOLERANCE
        ):
            blocks[-1].append(band)
        else:
            blocks.append([band])
    return blocks


#: أكبر مسافة رأسية بين سطرين لسه في نفس الجدول = أكبر من كذا ضعف العادية.
ROW_GAP_FACTOR: Final = 2.5
#: أقل مسافة رأسية تفصل جدولين، حتى لو الجدول كله سطوره متقاربة.
ROW_GAP_MIN: Final = 18.0


def _blocks_by_rows(
    bands: list[list[tuple[float, float, float, str]]],
) -> list[list[list[tuple[float, float, float, str]]]]:
    """تجميع **بالإحداثي y**: السطور المتقاربة رأسيًا صفوف في نفس الجدول.

    ده مش تجميع بمحاذاة خانة: في العربي الخانة الأولى بتطول وتقصر مع طول الاسم،
    فالمحاذاة كانت بتقطّع الجدول وييجي منه جزء بس (٣ صفوف من ٥). الصفوف بتتحدد
    بمراكزها الرأسية — الكلمات اللي على نفس خط القاعدة = صف واحد، مهما اختلفت
    أطوال الخلايا — والفراغ الرأسي الكبير بيفصل جدولين.
    """
    if not bands:
        return []
    centres = [band[0][2] for band in bands]
    gaps = sorted(
        gap for index in range(len(centres) - 1) if (gap := centres[index + 1] - centres[index]) > 0
    )
    typical = gaps[len(gaps) // 4] if gaps else 0.0
    threshold = max(ROW_GAP_MIN, ROW_GAP_FACTOR * typical)
    blocks: list[list[list[tuple[float, float, float, str]]]] = []
    for band in bands:
        if len(_anchors(band)) < 2:
            blocks.append([band])
            continue
        if blocks and len(_anchors(blocks[-1][-1])) >= 2:
            previous = blocks[-1][-1][0][2]
            if band[0][2] - previous <= threshold:
                blocks[-1].append(band)
                continue
        blocks.append([band])
    return blocks


def find_text_tables(words: list[Any], *, expected_columns: int | None = None) -> list[FoundTable]:
    """الجداول اللي بلا خطوط: صفوف متتالية بتشترك في نفس مواضع الأعمدة.

    الطريقة: الكلمات بتتقسم سطور، وكل سطر بيتحوّل لمواضع بدايات كلماته. الصفوف
    اللي بتشترك في نفس المواضع (بنسبة كافية) بتتلم في بلوك، والبلوك اللي فيه
    ٣ صفوف وعمودين على الأقل بيتحوّل لجدول.

    كلام عادي مش جدول: بدايات كلماته بتتغيّر من سطر لسطر، فمفيش بلوك بيتكوّن.
    """
    rows = _word_rows(words)
    if len(rows) < MIN_TEXT_ROWS:
        return []
    bands = _row_bands(rows)
    found = _tables_from_blocks(_blocks_by_position(bands))
    # التمريرة التانية للملفات المرسومة: الأرقام بتحاذى يمين، فمش بتشترك في
    # مواضع البداية، والجدول كان بيتفوّت خالص أو بيتقطع. التمريرة اللي بتغطي
    # صفوف أكتر هي اللي بترجع — مش أول واحدة بتطلع جدول.
    # التمريرات التانية للملفات اللي التمريرة الأولى ما لقيت فيها جدول: الملفات
    # المرسومة برمجيًا. جدول لقته التمريرة الأولى بيفضل زي ما هو — التغيير في
    # التمريرات التانية كان بيوصل لجدول جوه جدول ويقصّه (٨ خلايا من ١٢).
    candidates = [found]
    if not found or (expected_columns is not None and abs(_widest(found) - expected_columns) > 1):
        candidates += [
            _tables_from_blocks(_blocks_by_first_column(bands)),
            # الصفوف بالإحداثي y: الخانة الأولى في العربي بتطول وتقصر، فالمحاذاة
            # عليها كانت بتقطّع الجدول (٣ صفوف من ٥). الأعمدة من مواضع الكلمات.
            _tables_from_blocks(_blocks_by_rows(bands), by_position=True),
        ]

    if expected_columns is not None:
        # عدد الأعمدة اللي الكشف شافه حَكَم على الترشيح: ترشيح بيطلّع ١٨ عمود
        # على جدول ١٠ ممرات مش ترشيح أحسن لمجرد إنه زوّد صف.
        matching = [tables for tables in candidates if abs(_widest(tables) - expected_columns) <= 1]
        if matching:
            candidates = matching
    found = max(candidates, key=lambda tables: (sum(len(t.cells) for t in tables), _widest(tables)))
    found.sort(key=lambda table: (table.bbox[1], table.bbox[0]))
    return found


def _widest(tables: list[FoundTable]) -> int:
    """أوسع جدول في مجموعة: عدد أعمدته."""
    return max((len(table.cells[0]) for table in tables), default=0)


def _tables_from_blocks(
    blocks: list[list[list[tuple[float, float, float, str]]]], *, by_position: bool = False
) -> list[FoundTable]:
    """بلوكات سطور → جداول: الأعمدة من مواضع الكلمات لما تدّي أعمدة أقل."""
    found: list[FoundTable] = []
    for block in blocks:
        if len(block) < MIN_TEXT_ROWS:
            continue
        multi = sum(1 for band in block if len(_anchors(band)) >= 2)
        if multi < MIN_MULTI_WORD_SHARE * len(block):
            continue
        columns = _cluster_with(
            starts=[anchor for band in block for anchor in _anchors(band)],
            tolerance=COLUMN_TOLERANCE,
        )
        if len(columns) < 2:
            continue
        if (
            min(columns[index + 1] - columns[index] for index in range(len(columns) - 1))
            < MIN_COLUMN_GAP
        ):
            continue
        left = min(word[0] for band in block for word in band) - 1.0
        right = max(word[1] for band in block for word in band) + 1.0
        # **الحدود من مواضع الكلمات، مش من عدد المسافات:** لما الفراغات بين
        # مجموعات الكلمات تدّي أعمدة أقل من مواضع البدايات، دي هي الصح —
        # «Rent Expense» خلية واحدة، مش عمودين.
        # الأعمدة من مواضع الكلمات في تمريرة الصفوف بس: جدول Shewhart بيطلع
        # ١٠ أعمدة من مواضع البدايات، والفراغات بينها متقاربة فتمريرة المواضع
        # كانت بتدمجهم (القياس: ١٠ ممرات، ٩ أعمدة).
        boundaries = _column_boundaries(block) if by_position else []
        if boundaries and len(boundaries) + 1 < len(columns):
            xs = [left, *boundaries, right]
        else:
            xs = [left] + [
                (columns[index] + columns[index + 1]) / 2 for index in range(len(columns) - 1)
            ]
            xs.append(right)
        centres = [band[0][2] for band in block]
        ys = [centres[0] - 1.0] + [
            (centres[index] + centres[index + 1]) / 2 for index in range(len(centres) - 1)
        ]
        ys.append(centres[-1] + 1.0)
        table = _table_from_grid(xs, ys, [word for band in block for word in band])
        if table is not None and not _looks_like_leaders(table):
            found.append(table)
    found.sort(key=lambda table: (table.bbox[1], table.bbox[0]))
    return found
